import os
from datetime import datetime, timezone

import psycopg
from pwdlib import PasswordHash

HOST = os.getenv("POSTGRES_HOST", "postgres")
PORT = int(os.getenv("POSTGRES_PORT", "5432"))
DB = os.getenv("POSTGRES_DB", "snowtech")
USER = os.getenv("POSTGRES_USER", "snowtech")
PASSWORD = os.getenv("POSTGRES_PASSWORD", "snowtech")
ADMIN_EMAIL = os.getenv("SNOWINN_ADMIN_EMAIL", "analista@snowinn.local").strip().lower()
ADMIN_PASSWORD = os.getenv("SNOWINN_ADMIN_PASSWORD", "TrocarAgora!2026")
SEED_GOV = os.getenv("SEED_GOVERNANCE_DEMO", "true").lower() in {"1", "true", "yes", "sim"}
SEED_CLIENT = os.getenv("SEED_CLIENT_DEMO", "false").lower() in {"1", "true", "yes", "sim"}
CLIENT_EMAIL = os.getenv("SNOWTECH_CLIENT_EMAIL", "cliente@snowtech.local").strip().lower()
CLIENT_PASSWORD = os.getenv("SNOWTECH_CLIENT_PASSWORD", "")

ph = PasswordHash.recommended()

conn = psycopg.connect(host=HOST, port=PORT, dbname=DB, user=USER, password=PASSWORD, autocommit=False)
try:
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM usuarios WHERE email=%s", (ADMIN_EMAIL,))
        row = cur.fetchone()
        if not row:
            cur.execute(
                """
                INSERT INTO usuarios (nome, email, senha_hash, perfil, saldo)
                VALUES (%s,%s,%s,'colaborador',1000.00)
                """,
                ("Analista SNOWINN", ADMIN_EMAIL, ph.hash(ADMIN_PASSWORD)),
            )
        else:
            cur.execute("UPDATE usuarios SET perfil='colaborador', ativo=TRUE WHERE email=%s", (ADMIN_EMAIL,))

        if SEED_CLIENT:
            if not CLIENT_PASSWORD or len(CLIENT_PASSWORD) < 8:
                raise ValueError("Cliente demonstrativo sem senha valida (minimo 8 caracteres).")
            if CLIENT_EMAIL == ADMIN_EMAIL:
                raise ValueError("O email do cliente deve ser diferente do email do colaborador.")
            cur.execute("SELECT id FROM usuarios WHERE email=%s", (CLIENT_EMAIL,))
            if cur.fetchone() is None:
                cur.execute(
                    """
                    INSERT INTO usuarios (nome, email, senha_hash, perfil, saldo)
                    VALUES (%s,%s,%s,'cliente',1000.00)
                    """,
                    ("Cliente de demonstração", CLIENT_EMAIL, ph.hash(CLIENT_PASSWORD)),
                )

        if SEED_GOV:
            cur.execute("SELECT id FROM incidentes WHERE titulo=%s LIMIT 1", ("Latência elevada na API SNOWTECH",))
            if cur.fetchone() is None:
                cur.execute(
                    """
                    INSERT INTO incidentes
                      (titulo, severidade, status, ocorreu_em, detectado_em, detalhes)
                    VALUES
                      (%s,'Medium','open',NOW(),NOW(),%s)
                    """,
                    (
                        "Latência elevada na API SNOWTECH",
                        "Incidente de demonstração utilizado para validação de monitoramento e governança na Sprint 1.",
                    ),
                )

            risk_name = "Degradação de desempenho e indisponibilidade da API SNOWTECH"
            cur.execute("SELECT id FROM riscos WHERE nome=%s LIMIT 1", (risk_name,))
            if cur.fetchone() is None:
                cur.execute(
                    """
                    INSERT INTO riscos
                      (nome, categoria, probabilidade, impacto, nivel, tratamento,
                       probabilidade_residual, impacto_residual, status, detalhes)
                    VALUES
                      (%s,'Operacional',3,4,'Alto','Mitigar',2,3,'open',%s)
                    """,
                    (
                        risk_name,
                        "Revisar consumo de recursos da API e containers, identificar endpoints com maior latência, ajustar capacidade e acompanhar disponibilidade e latência.",
                    ),
                )

    conn.commit()
    print("Seed concluído: colaborador interno, cliente opcional e dados demonstrativos verificados.")
finally:
    conn.close()
