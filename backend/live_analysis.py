"""SNOWINN: near-real-time, read-only observability analysis.

Does not invent incidents, metrics, links to risks, or synthetic security events.
Authenticated by the existing collaborator RBAC dependency.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from time import time
from urllib.parse import urlencode
from urllib.request import Request as URLRequest, urlopen
import json

from fastapi import Depends, Request
from sqlalchemy import text


P95_QUERY = 'histogram_quantile(0.95, sum by (le) (rate(snowtech_http_request_duration_seconds_bucket[5m]))) * 1000'
REQ_QUERY = 'sum(rate(snowtech_http_requests_total[5m]))'
ERR_QUERY = '(sum(rate(snowtech_http_requests_total{status=~"5.."}[5m]))) or on() (0 * sum(rate(snowtech_http_requests_total[5m])))'
CPU_QUERY = '100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])))'
MEM_QUERY = '100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)'


def install_live_analysis(app, engine, internal_user, prometheus_url, loki_url, alertmanager_url):
    def fetch_json(url):
        try:
            with urlopen(URLRequest(url, headers={'Accept': 'application/json'}), timeout=3) as response:
                if response.status != 200:
                    return None
                return json.loads(response.read(350_000).decode('utf-8'))
        except (OSError, ValueError, UnicodeError):
            return None

    def instant(query):
        data = fetch_json(prometheus_url.rstrip('/')+'/api/v1/query?'+urlencode({'query':query}))
        if not isinstance(data, dict) or data.get('status') != 'success':
            return {'ok':False, 'value':None, 'sample_at':None}
        results = data.get('data', {}).get('result', [])
        if not results:
            return {'ok':True, 'value':None, 'sample_at':None}
        try:
            sample = results[0]['value']
            value = float(sample[1])
            if value != value or value in (float('inf'),float('-inf')):
                value = None
            return {'ok':True,'value':value,'sample_at':float(sample[0])}
        except (TypeError, ValueError, IndexError, KeyError):
            return {'ok':True,'value':None,'sample_at':None}

    def range_query(query, now):
        params=urlencode({'query':query,'start':int(now-900),'end':int(now),'step':15})
        data=fetch_json(prometheus_url.rstrip('/')+'/api/v1/query_range?'+params)
        if not isinstance(data,dict) or data.get('status')!='success':
            return None
        result=data.get('data',{}).get('result',[])
        if not result:
            return []
        try:
            values=result[0]['values']
            points=[]
            for ts,val in values[-65:]:
                num=float(val)
                if num==num and num not in (float('inf'),float('-inf')):
                    points.append({'t':int(float(ts)*1000),'value':round(num,4)})
            return points
        except (ValueError,TypeError,KeyError,IndexError):
            return []

    def alert_data():
        body=fetch_json(alertmanager_url.rstrip('/')+'/api/v2/alerts')
        if not isinstance(body,list):
            return None
        return [{
            'name':str(a.get('labels',{}).get('alertname','Alerta')),
            'severity':str(a.get('labels',{}).get('severity','warning')),
            'state':str(a.get('status',{}).get('state','unknown')),
            'started_at':a.get('startsAt'),
            'summary':str(a.get('annotations',{}).get('summary',''))[:240]
        } for a in body[:30] if isinstance(a,dict)]

    def loki_data(now):
        params=urlencode({'query':'{job="docker"}', 'start':str(int((now-600)*1e9)),
                          'end':str(int(now*1e9)), 'limit':15,'direction':'BACKWARD'})
        body=fetch_json(loki_url.rstrip('/')+'/loki/api/v1/query_range?'+params)
        if not isinstance(body,dict) or body.get('status')!='success':
            return None
        rows=[]
        for stream in body.get('data',{}).get('result',[]):
            labels=stream.get('stream',{})
            for ns,line in stream.get('values',[]):
                try: at=datetime.fromtimestamp(int(ns)/1e9,timezone.utc).isoformat()
                except (ValueError,OverflowError): continue
                rows.append({'timestamp':at,'source':str(labels.get('container',labels.get('job','docker')))[:90],
                             'message':str(line).strip()[:340]})
        return sorted(rows,key=lambda r:r['timestamp'],reverse=True)[:15]

    def db_data():
        with engine.connect() as conn:
            incidents=conn.execute(text('''
                SELECT id, titulo, severidade, status, ocorreu_em, detectado_em, recuperado_em
                FROM incidentes WHERE id >= 2 ORDER BY COALESCE(detectado_em,ocorreu_em) DESC LIMIT 12
            ''')).mappings().all()
            events=conn.execute(text('''
                SELECT id, tipo, severidade, http_status, criado_em
                FROM eventos_seguranca WHERE criado_em >= NOW() - INTERVAL '15 minutes' AND criado_em >= TIMESTAMPTZ '2026-11-07 16:00:00+00'
                ORDER BY criado_em DESC LIMIT 20
            ''')).mappings().all()
            transactions=conn.execute(text('''
                SELECT id, valor, status, criado_em
                FROM transacoes WHERE criado_em >= NOW() - INTERVAL '15 minutes'
                ORDER BY criado_em DESC LIMIT 20
            ''')).mappings().all()
            transaction_counts=conn.execute(text('''
                SELECT COUNT(*) AS total,
                       COUNT(*) FILTER (WHERE status='aprovada') AS approved,
                       COUNT(*) FILTER (WHERE status='recusada') AS rejected
                FROM transacoes WHERE criado_em >= NOW() - INTERVAL '15 minutes'
            ''')).mappings().one()
        return {
            'transactions':[{'id':tx['id'],'valor':float(tx['valor']),'status':tx['status'],
                'criado_em':tx['criado_em'].isoformat() if tx.get('criado_em') else None} for tx in transactions],
            'transaction_counts':{k:int(transaction_counts[k]) for k in ('total','approved','rejected')},
            'incidents':[{**dict(i), **{k:i[k].isoformat() if i.get(k) else None for k in ('ocorreu_em','detectado_em','recuperado_em')}} for i in incidents],
            'security_events':[{**dict(ev),'criado_em':ev['criado_em'].isoformat() if ev.get('criado_em') else None} for ev in events],
        }

    @app.get('/api/internal/live-insights')
    def live_insights(request:Request, usuario=Depends(internal_user)):
        """Analysis of actual sources; intended for an authenticated 15 s browser poll."""
        now=time()
        tasks={
            'up':lambda:instant('up{job="snowtech-api"}'),
            'p95':lambda:instant(P95_QUERY),
            'rps':lambda:instant(REQ_QUERY),
            'errors':lambda:instant(ERR_QUERY),
            'cpu':lambda:instant(CPU_QUERY),
            'memory':lambda:instant(MEM_QUERY),
            'trend_p95':lambda:range_query(P95_QUERY,now),
            'trend_rps':lambda:range_query(REQ_QUERY,now),
            'alerts':alert_data,
            'logs':lambda:loki_data(now),
            'database':db_data,
        }
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures={name:pool.submit(fn) for name,fn in tasks.items()}
            result={}
            for name,future in futures.items():
                try:result[name]=future.result(timeout=5)
                except Exception:result[name]=None

        monitored=result.get('up') or {}
        age=round(max(0,now-monitored['sample_at']),1) if monitored.get('sample_at') is not None else None
        prom_online=bool(monitored.get('ok'))
        prom_status='offline' if not prom_online else ('unknown' if age is None else ('stale' if age>60 else 'online'))
        sources=[
            {'name':'Prometheus','status':prom_status,'freshness_seconds':age,
             'detail':'API monitorada UP' if monitored.get('value')==1 else ('API monitorada DOWN' if monitored.get('value')==0 else 'Sem amostra recente da API')},
            {'name':'Alertmanager','status':'online' if result['alerts'] is not None else 'offline',
             'freshness_seconds':None,'detail':'API de alertas consultável' if result['alerts'] is not None else 'Consulta indisponível'},
            {'name':'Loki','status':'online' if result['logs'] is not None else 'offline',
             'freshness_seconds':None,'detail':('Sem logs nos últimos 10 minutos' if result['logs']==[] else 'Consulta de logs realizada') if result['logs'] is not None else 'Consulta indisponível'},
            {'name':'PostgreSQL','status':'online' if result['database'] is not None else 'offline',
             'freshness_seconds':None,'detail':'Consulta aos registros confirmada' if result['database'] is not None else 'Consulta indisponível'},
        ]
        metric_mapping={'api_up':'up','p95_ms':'p95','requests_per_second':'rps','http_5xx_per_second':'errors','cpu_pct':'cpu','memory_pct':'memory'}
        metrics={key:(round(result.get(src,{}).get('value'),3) if isinstance(result.get(src),dict) and result[src].get('value') is not None else None) for key,src in metric_mapping.items()}
        # Metrics from an absent/stale Prometheus sample must never appear as fresh values.
        if prom_status != 'online':
            metrics={key: None for key in metric_mapping}
        findings=[]
        def issue(level,title,detail,source,action):
            findings.append({'severity':level,'title':title,'detail':detail,'source':source,'recommendation':action})

        for src in sources:
            if src['status'] in ('offline','stale','unknown'):
                issue('warning','Fonte sem confirmação atual: '+src['name'],src['detail'],src['name'],
                      'Verifique a conexão, a coleta e o horário da última amostra; não trate ausência de dados como normalidade.')
        if metrics['api_up']==0 and prom_status!='stale':
            issue('critical','API indisponível','Prometheus informou up=0 para o job snowtech-api.','Prometheus',
                  'Investigue container da API, health check, Nginx e disponibilidade do PostgreSQL.')
        p95=metrics['p95_ms']
        if p95 is not None and p95>500:
            issue('warning','Latência P95 acima de 500 ms',f'P95 atual: {p95:.2f} ms na janela de 5 min.','Prometheus',
                  'Correlacione latência com volume de requisições, recursos e logs; confirme duração da condição.')
        if metrics['http_5xx_per_second'] is not None and metrics['http_5xx_per_second']>0:
            issue('warning','Erros HTTP 5xx observados',f'Taxa de erros: {metrics["http_5xx_per_second"]:.3f}/s na janela de 5 min.','Prometheus',
                  'Verifique logs e a rota responsável; não conclua a causa apenas pela taxa.')
        alerts=result.get('alerts')
        if alerts:
            issue('warning',f'{len(alerts)} alerta(s) reportado(s) pelo Alertmanager',
                  'Alertas presentes na API do Alertmanager.','Alertmanager','Confira estado firing e regra PromQL antes de abrir incidente.')
        database=result['database'] or {'incidents':[],'security_events':[],'transactions':[],'transaction_counts':{'total':None,'approved':None,'rejected':None}}
        events=database['security_events']
        failures=sum(1 for ev in events if ev.get('tipo')=='AUTH_FAILED')
        rate_limits=sum(1 for ev in events if ev.get('tipo')=='RATE_LIMIT_EXCEEDED')
        if failures>=5: issue('warning','Falhas de autenticação recentes',f'{failures} registro(s) retornados nos últimos 15 minutos (amostra de até 20).','PostgreSQL','Verifique origem e período; não presuma ataque sem correlação.')
        if rate_limits>0: issue('warning','Limitação de requisições acionada',f'{rate_limits} registro(s) recentes de RATE_LIMIT_EXCEEDED.','PostgreSQL','Investigue os IPs e confirme o funcionamento do controle sem expor credenciais.')
        if not findings:
            if all(x['status']=='online' for x in sources) and metrics['api_up']==1:
                status='normal'
            else:
                status='unknown'
                issue('info','Dados insuficientes para concluir normalidade','Nem todas as condições estão confirmadas.','SNOWINN','Aguarde uma coleta completa e verifique as fontes.')
        else:
            status='critical' if any(x['severity']=='critical' for x in findings) else 'attention'
        return {
            'observed_at':datetime.fromtimestamp(now,timezone.utc).isoformat(),
            'sampling':{'browser_refresh_seconds':15,'prometheus_scrape_seconds':15,'range_minutes':15,
                        'note':'Atualização quase em tempo real. Regras com for:30s podem demorar mais para disparar; não é fluxo instantâneo.'},
            'status':status,'sources':sources,'metrics':metrics,
            'trends':{'p95_ms':result.get('trend_p95') if prom_status=='online' else None,
                      'requests_per_second':result.get('trend_rps') if prom_status=='online' else None},
            'alerts':alerts or [],'alerts_available':alerts is not None,
            'recent_logs':result.get('logs') or [],'logs_available':result['logs'] is not None,
            'incidents':database['incidents'],'security_events':events,
            'transactions':database['transactions'],'transaction_counts':database['transaction_counts'],
            'database_available':result['database'] is not None,'findings':findings,
            'disclaimer':'Achados automáticos baseados em regras; não representam incidentes confirmados nem diagnóstico causal.'
        }
