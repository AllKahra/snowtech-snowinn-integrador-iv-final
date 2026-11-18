#!/usr/bin/env python3
"""Assistente offline que cria .env local; Python stdlib apenas."""
import getpass
import os
import re
import secrets
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / '.env'


def ask(question, default=None):
    suffix = f' [{default}]' if default is not None else ''
    try:
        text = input(f'{question}{suffix}: ').strip()
    except (EOFError, KeyboardInterrupt):
        print('\n[INTERROMPIDO] Nada foi gravado.')
        raise SystemExit(1)
    return text or (default if default is not None else '')


def ask_regex(question, default, pat, note):
    while True:
        val = ask(question, default)
        if re.fullmatch(pat, val):
            return val
        print(f'[ATENCAO] {note}')


def yesno(question, default=True):
    while True:
        v = ask(question + ' (s/n)', 's' if default else 'n').lower()
        if v in ('s', 'sim', 'y', 'yes'): return True
        if v in ('n', 'nao', 'não', 'no'): return False
        print('Responda s ou n.')


def password(label, prefix='', min_len=12):
    print(f'\nSenha de {label}:')
    print('  [1] Gerar senha forte automaticamente (recomendado)')
    print('  [2] Digitar minha propria senha sem exibi-la')
    while True:
        opt = ask('Escolha', '1')
        if opt == '1':
            value = prefix + secrets.token_hex(24)
            print('  [OK] Senha gerada; sera guardada apenas no .env local.')
            return value
        if opt == '2':
            print('  Caracteres aceitos: letras, numeros, ponto, hifen e underscore.')
            print('  Essa restricao preserva compatibilidade com SQLAlchemy e Docker Compose.')
            try:
                a = getpass.getpass('  Digite: ')
                b = getpass.getpass('  Confirme: ')
            except (EOFError, KeyboardInterrupt):
                print('\n[INTERROMPIDO] Nada foi gravado.')
                raise SystemExit(1)
            if a != b:
                print('  [ERRO] As senhas nao coincidem.'); continue
            if len(a) < min_len or re.fullmatch(r'[A-Za-z0-9_.-]+', a) is None:
                print(f'  [ERRO] Minimo {min_len} caracteres e apenas os caracteres listados.'); continue
            return a
        print('Escolha 1 ou 2.')


def port_available(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(('127.0.0.1', port))
            return True
        except OSError:
            return False


def ask_port(label, default, selected):
    while True:
        raw = ask(f'Porta local de {label}', str(default))
        if not raw.isdigit() or not (1024 <= int(raw) <= 65535):
            print('  [ERRO] Escolha uma porta entre 1024 e 65535.');continue
        port = int(raw)
        if port in selected:
            print('  [ERRO] Esta porta ja foi escolhida para outro servico.');continue
        if not port_available(port):
            print('  [ERRO] Porta ocupada no host. Escolha outra (sem parar seus containers atuais).');continue
        selected.add(port)
        return str(port)


def main():
    print('='*65)
    print(' SNOWTECH + SNOWINN | CONFIGURACAO GUIADA DA NOVA INSTALACAO')
    print('='*65)
    print('Este assistente NAO altera o projeto anterior, containers ou GitHub.')
    print('Os e-mails sao usuarios de teste locais; NAO cria caixas de e-mail.')
    print('Nao compartilhe o arquivo .env em prints, ZIP ou GitHub.\n')
    if ENV.exists():
        print('[PROTEGIDO] Ja existe .env nesta pasta; ele NAO sera sobrescrito.')
        print('Para consultar as configuracoes sem mostrar senhas: ./assistente.sh -> Status.')
        print('Se precisar trocar senha de um banco ja iniciado, nao basta editar .env: consulte a documentacao.')
        return 0
    if not yesno('Deseja criar configuracao local desta instalacao agora?', True):
        print('[SAIDA] Nenhuma configuracao foi modificada.');return 0
    project = ask_regex('Nome isolado do projeto Docker', 'snowinn-integrador-final', r'[a-z][a-z0-9_-]{2,45}', 'Use letras minusculas, numeros, - ou _. Comece com letra.')
    print('\nPORTAS - os valores padrao sao diferentes do ambiente antigo (18080, 19090 etc.).')
    used = set()
    app = ask_port('SNOWTECH e SNOWINN', 28080, used)
    prom = ask_port('Prometheus', 29090, used)
    loki = ask_port('Loki', 23100, used)
    alert = ask_port('Alertmanager', 29093, used)
    grafana = ask_port('Grafana direto', 23000, used)
    print('\nBANCO DE DADOS - nomes internos; nao sao contas de e-mail.')
    db = ask_regex('Nome do banco', 'snowtech', r'[a-z][a-z0-9_]{1,48}', 'Use letras minusculas, numeros e _.')
    dbuser = ask_regex('Usuario PostgreSQL', 'snowtech', r'[a-z][a-z0-9_]{1,48}', 'Use letras minusculas, numeros e _.')
    dbpass = password('PostgreSQL', 'Pg')
    jwt = secrets.token_hex(32)
    print('  [OK] JWT_SECRET gerado com 256 bits de entropia.')
    guser = ask_regex('Usuario administrador Grafana', 'admin', r'[A-Za-z][A-Za-z0-9_.-]{1,30}', 'Sem espacos; use letras/numeros/._-')
    gpass = password('administrador Grafana', 'Gr')
    gdbpass = password('conta de leitura do Grafana no banco', 'Gd')
    print('\nCOLABORADOR SNOWINN - conta criada no banco local.')
    mailregex=r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}'
    internal_email = ask_regex('E-mail de login do colaborador', 'analista@snowinn.local', mailregex, 'Use endereco com formato valido, por exemplo analista@snowinn.local.')
    internalpass = password('colaborador SNOWINN', 'Sn')
    seed_client = yesno('Criar um cliente demonstrativo para a SNOWTECH?', True)
    clientemail = 'cliente@snowtech.local'; clientpass = ''
    if seed_client:
        while True:
            clientemail = ask_regex('E-mail de login do cliente', 'cliente@snowtech.local', mailregex, 'Exemplo: cliente@snowtech.local.')
            if clientemail.lower() != internal_email.lower():break
            print('[ERRO] Cliente e colaborador nao podem ter o mesmo e-mail.')
        clientpass = password('cliente SNOWTECH', 'Cl')
    demo = yesno('Incluir um incidente aberto e risco estruturado de EXEMPLO no banco novo?', True)
    rows = [
        ('COMPOSE_PROJECT_NAME',project), ('POSTGRES_DB',db), ('POSTGRES_USER',dbuser),
        ('POSTGRES_PASSWORD',dbpass), ('JWT_SECRET',jwt), ('ACCESS_TOKEN_EXPIRE_MINUTES','60'),
        ('APP_PORT',app),('PROMETHEUS_PORT',prom),('LOKI_PORT',loki),
        ('ALERTMANAGER_PORT',alert),('GRAFANA_PORT',grafana),
        ('GRAFANA_ADMIN_USER',guser),('GRAFANA_ADMIN_PASSWORD',gpass),
        ('GRAFANA_DB_PASSWORD',gdbpass),('GRAFANA_ROOT_URL',f'http://localhost:{app}/grafana/'),
        ('SNOWINN_ADMIN_EMAIL',internal_email.lower()),('SNOWINN_ADMIN_PASSWORD',internalpass),
        ('SEED_CLIENT_DEMO','true' if seed_client else 'false'),
        ('SNOWTECH_CLIENT_EMAIL',clientemail.lower()),
        ('SNOWTECH_CLIENT_PASSWORD',clientpass if seed_client else 'NOT_SET'),
        ('SEED_GOVERNANCE_DEMO','true' if demo else 'false'),
    ]
    print('\nRESUMO (sem exibir senhas):')
    print('  Projeto Docker: ',project)
    print('  Sites:          ',f'http://localhost:{app}/ e /snowinn/')
    print('  Grafana:        ',f'http://localhost:{app}/grafana/')
    print('  Prometheus:     ',f'http://localhost:{prom}/targets')
    print('  Colaborador:    ',internal_email)
    print('  Cliente demo:   ',clientemail if seed_client else 'nao sera criado')
    if not yesno('Gravar estas configuracoes em .env local (nao rastreado pelo Git)?', True):
        print('[CANCELADO] Nenhum arquivo criado.');return 0
    oldmask = os.umask(0o077)
    try:
        fd = os.open(ENV, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as outf:
            outf.write('# Configuracao LOCAL; NUNCA envie este arquivo ao GitHub.\n')
            for key, value in rows:
                if '\n' in value or '\r' in value or '\x00' in value:
                    raise ValueError('Valor invalido')
                outf.write(f'{key}={value}\n')
    finally:
        os.umask(oldmask)
    print('\n[OK] .env criado com permissoes 600; nenhuma senha foi exibida.')
    print('As senhas manuais ficam somente no .env. Para recuperar senha gerada, abra esse arquivo LOCALMENTE.')
    print('PROXIMO PASSO: ./assistente.sh (escolha instalar/iniciar, preferencialmente em VM limpa).')
    return 0

if __name__ == '__main__':
    try: sys.exit(main())
    except FileExistsError:
        print('[PROTEGIDO] .env ja existe, nao vou sobrescrever.')
        sys.exit(1)
