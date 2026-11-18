"""SNOWINN Studio: telemetria verificável e dossiê de incidente autenticado.

Sem alteração no esquema do banco e sem criar dados sintéticos.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from time import perf_counter, time
from xml.sax.saxutils import escape as xml_escape
import json
import urllib.request
import zipfile

from fastapi import Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import text


def install_studio_routes(app, engine, internal_user, prometheus_url, loki_url, alertmanager_url):
    """Registration is explicit: all new endpoints require the existing RBAC dependency."""

    def safe_get(url: str):
        start = perf_counter()
        try:
            req = urllib.request.Request(url, headers={'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=2.5) as response:
                body = response.read(250_000)
                if response.status != 200:
                    return False, None, round((perf_counter()-start)*1000, 1)
                try:
                    data = json.loads(body)
                except (ValueError, UnicodeError):
                    data = {}
                return True, data, round((perf_counter()-start)*1000, 1)
        except Exception:
            return False, None, round((perf_counter()-start)*1000, 1)

    @app.get('/api/internal/source-health')
    def studio_source_health(request: Request, usuario=Depends(internal_user)):
        # A rota é protegida por JWT + perfil colaborador na dependência existente.
        result = []
        checked_at = datetime.now(timezone.utc).isoformat()
        start = perf_counter()
        try:
            with engine.connect() as conn:
                conn.execute(text('SELECT 1'))
            result.append({'name':'PostgreSQL','status':'online','latency_ms':round((perf_counter()-start)*1000,1),'detail':'SELECT 1 confirmado','freshness_seconds':None})
        except Exception:
            result.append({'name':'PostgreSQL','status':'offline','latency_ms':None,'detail':'Consulta indisponível','freshness_seconds':None})

        import urllib.parse
        url = prometheus_url.rstrip('/') + '/api/v1/query?' + urllib.parse.urlencode({'query':'up{job="snowtech-api"}'})
        ok, value, elapsed = safe_get(url)
        samples = ((value or {}).get('data') or {}).get('result') or []
        sample = samples[0].get('value') if samples else None
        age = round(max(0, time()-float(sample[0])),1) if sample else None
        is_up = bool(sample and str(sample[1]) == '1')
        # Não confundir API down com Prometheus down; a origem continua online se respondeu.
        prom_status = 'offline' if not ok else ('unknown' if age is None else ('stale' if age > 60 else 'online'))
        result.append({'name':'Prometheus','status':prom_status,'latency_ms':elapsed if ok else None,
                       'detail':f'API monitorada: {"UP" if is_up else "DOWN"}' if age is not None else 'Sem amostra da API',
                       'freshness_seconds':age})

        ok, _, elapsed = safe_get(loki_url.rstrip('/') + '/loki/api/v1/labels')
        result.append({'name':'Loki','status':'online' if ok else 'offline','latency_ms':elapsed if ok else None,
                       'detail':'API de consulta acessível' if ok else 'API de consulta indisponível',
                       'freshness_seconds':None})
        ok, _, elapsed = safe_get(alertmanager_url.rstrip('/') + '/api/v2/status')
        result.append({'name':'Alertmanager','status':'online' if ok else 'offline','latency_ms':elapsed if ok else None,
                       'detail':'API v2 acessível' if ok else 'API de alertas indisponível',
                       'freshness_seconds':None})
        return {'checked_at':checked_at,'sources':result,'explanation':'Saúde da fonte, não ausência de incidentes. Loki/Alertmanager indicam conectividade; só o Prometheus expõe idade da amostra.'}

    def incident_record(incident_id: int):
        with engine.connect() as conn:
            record = conn.execute(text('''
                SELECT id,titulo,severidade,status,ocorreu_em,detectado_em,recuperado_em,detalhes,criado_em,atualizado_em
                FROM incidentes WHERE id=:id AND id >= 2
            '''), {'id':incident_id}).mappings().first()
            if not record:
                raise HTTPException(status_code=404,detail='Incidente não encontrado.')
            incident = dict(record)
            anchor = incident.get('ocorreu_em') or incident.get('criado_em')
            # Apenas registros próximos no tempo; NÃO pressupõe vínculo causal.
            events = conn.execute(text('''
                SELECT id, tipo, severidade, http_status, criado_em, detalhe
                FROM eventos_seguranca
                WHERE criado_em >= :start AND criado_em <= :end
                  AND criado_em >= TIMESTAMPTZ '2026-11-07 16:00:00+00'
                ORDER BY criado_em ASC LIMIT 30
            '''), {'start':anchor-timedelta(hours=1),'end':(incident.get('recuperado_em') or anchor)+timedelta(hours=1)}).mappings().all()
        stamps={key:incident.get(key) for key in ['ocorreu_em','detectado_em','recuperado_em']}
        def diff(start,end):
            return round((stamps[end]-stamps[start]).total_seconds(),2) if stamps[start] and stamps[end] else None
        timeline=[{'label':label,'timestamp':incident[k].isoformat(),'kind':k}
                  for k,label in [('ocorreu_em','Ocorrência registrada'),('detectado_em','Detecção registrada'),('recuperado_em','Recuperação registrada')]
                  if incident.get(k)]
        return {
            'incident':incident,
            'mttd_seconds':diff('ocorreu_em','detectado_em'),
            'mttr_seconds':diff('detectado_em','recuperado_em'),
            'timeline':timeline,
            'nearby_security_events':[dict(row) for row in events],
            'relationship_note':'Eventos de segurança por proximidade temporal, não necessariamente relacionados. Não há vínculo automático comprovado com alerta ou risco.',
            'record_source':'PostgreSQL · incidentes / eventos_seguranca',
            'exported_at':datetime.now(timezone.utc).isoformat(),
        }

    @app.get('/api/internal/casebook')
    def studio_casebook_list(request: Request, usuario=Depends(internal_user)):
        with engine.connect() as conn:
            rows=conn.execute(text('''SELECT id, titulo, severidade, status, ocorreu_em, detectado_em, recuperado_em
                FROM incidentes WHERE id >= 2 ORDER BY COALESCE(ocorreu_em,detectado_em) DESC LIMIT 100''')).mappings().all()
        return {'incidents':[dict(row) for row in rows], 'source':'PostgreSQL','scope':'últimos 100 incidentes por ocorrência/detecção'}

    @app.get('/api/internal/casebook/{incident_id}')
    def studio_casebook_detail(incident_id: int, request: Request, usuario=Depends(internal_user)):
        return incident_record(incident_id)

    def create_pdf(data):
        # ReportLab é instalado apenas com o backend; documento A4 legível, sem links externos.
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

        buff=BytesIO();doc=SimpleDocTemplate(buff,pagesize=A4,leftMargin=20*mm,rightMargin=20*mm,topMargin=20*mm,bottomMargin=20*mm)
        navy=colors.HexColor('#10223A');muted=colors.HexColor('#4A627D');teal=colors.HexColor('#047C8E')
        styles={
            'title':ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=20,leading=26,textColor=navy,spaceAfter=14),
            'section':ParagraphStyle('section',fontName='Helvetica-Bold',fontSize=12,leading=17,textColor=teal,spaceBefore=13,spaceAfter=8),
            'body':ParagraphStyle('body',fontName='Helvetica',fontSize=9.4,leading=14,textColor=navy,spaceAfter=6),
            'caption':ParagraphStyle('caption',fontName='Helvetica',fontSize=8.5,leading=13,textColor=muted,spaceAfter=6),
        }
        P=lambda v,style='body':Paragraph(xml_escape(str(v if v is not None else 'N/A')).replace('\n','<br/>'),styles[style])
        i=data['incident']; story=[P('SNOWINN  /  INCIDENT CASEBOOK','caption'),P(f"Dossiê do incidente INC-{i['id']:03d}",'title'),P(i['titulo']),P('Relatório gerado a partir do banco de dados autenticado. Incidente de teste controlado, com registros reais do laboratorio.','caption')]
        details=[['Campo','Registro'],['Status',i['status']],['Severidade',i['severidade']],['MTTD (s)',str(data['mttd_seconds'] if data['mttd_seconds'] is not None else 'N/A')],['MTTR (s)',str(data['mttr_seconds'] if data['mttr_seconds'] is not None else 'N/A')]]
        t=Table([[P(a),P(b)] for a,b in details],colWidths=[48*mm,112*mm],hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#EDF6FA')),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F8FAFC')]),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#D9E6EE')),('LEFTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
        story.extend([t,P('Linha do tempo','section')])
        for event in data['timeline']:story.append(P(f"{event['label']}: {event['timestamp']}"))
        story.extend([P('Descrição armazenada','section'),P(i.get('detalhes') or 'Sem descrição complementar no banco.'),P('Eventos registrados próximos no tempo','section'),P(data['relationship_note'],'caption')])
        if data['nearby_security_events']:
            for ev in data['nearby_security_events'][:15]:story.append(P(f"{ev['criado_em']}  |  {ev['tipo']}  |  severidade {ev['severidade']}"))
        else:story.append(P('Nenhum evento registrado na janela consultada.'))
        story.extend([P('Rastreabilidade e limitações','section'),P('Fonte: PostgreSQL (incidentes, eventos_seguranca). Valores calculados a partir dos horários persistidos. O identificador do incidente não implica vínculo automático a um alerta ou risco.'),P('A integridade pode ser verificada com os SHA-256 presentes no pacote. Um hash isolado não comprova autoria ou cadeia de custódia completa.','caption'),P('Gerado em UTC: '+data['exported_at'],'caption')])
        doc.build(story)
        return buff.getvalue()

    @app.get('/api/internal/casebook/{incident_id}/evidence')
    def studio_casebook_export(incident_id:int,request:Request,usuario=Depends(internal_user)):
        data=incident_record(incident_id)
        pdf=create_pdf(data)
        raw=json.dumps(data,ensure_ascii=False,indent=2,default=str).encode('utf-8')
        files={f'INC-{incident_id:03d}-dossie.pdf':pdf,f'INC-{incident_id:03d}-registro.json':raw}
        hashes={k:sha256(v).hexdigest() for k,v in files.items()}
        manifest={'incident_id':incident_id,'generated_at':data['exported_at'],'files_sha256':hashes,'note':'Verifica integridade dos arquivos. Não constitui cadeia de custódia por si só.'}
        files['manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf-8')
        files['SHA256SUMS.txt']=(''.join(f'{sha256(v).hexdigest()}  {k}\n' for k,v in files.items())).encode('utf-8')
        buf=BytesIO()
        with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for k,v in files.items(): archive.writestr(k,v)
        blob=buf.getvalue()
        return Response(content=blob,media_type='application/zip',headers={
            'Content-Disposition':f'attachment; filename="SNOWINN_INC-{incident_id:03d}_evidencias.zip"',
            'X-Content-Type-Options':'nosniff',
            'X-Evidence-SHA256':sha256(blob).hexdigest(),
        })
