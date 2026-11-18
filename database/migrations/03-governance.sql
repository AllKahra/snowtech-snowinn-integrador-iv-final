-- Extensões de governança e observabilidade do ambiente base
-- Executado pelo serviço one-shot snowtech-migrate.

CREATE TABLE IF NOT EXISTS incidentes (
    id BIGSERIAL PRIMARY KEY,
    titulo VARCHAR(255) NOT NULL,
    severidade VARCHAR(20) NOT NULL DEFAULT 'Medium',
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    ocorreu_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    detectado_em TIMESTAMPTZ,
    recuperado_em TIMESTAMPTZ,
    detalhes TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_incidentes_status ON incidentes(status);
CREATE INDEX IF NOT EXISTS idx_incidentes_detectado ON incidentes(detectado_em DESC);

CREATE TABLE IF NOT EXISTS riscos (
    id BIGSERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    categoria VARCHAR(80) NOT NULL DEFAULT 'Operacional',
    probabilidade INTEGER NOT NULL CHECK (probabilidade BETWEEN 1 AND 5),
    impacto INTEGER NOT NULL CHECK (impacto BETWEEN 1 AND 5),
    nivel VARCHAR(20) NOT NULL,
    tratamento VARCHAR(40) NOT NULL DEFAULT 'Mitigar',
    probabilidade_residual INTEGER CHECK (probabilidade_residual BETWEEN 1 AND 5),
    impacto_residual INTEGER CHECK (impacto_residual BETWEEN 1 AND 5),
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    detalhes TEXT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_riscos_status ON riscos(status);
CREATE INDEX IF NOT EXISTS idx_riscos_score ON riscos((probabilidade * impacto));

-- Conta de leitura do Grafana. O segredo vem do psql -v grafana_password=...
SELECT 'CREATE ROLE grafana_reader LOGIN'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'grafana_reader')
\gexec

SELECT format('ALTER ROLE grafana_reader WITH LOGIN PASSWORD %L', :'grafana_password')
\gexec

GRANT CONNECT ON DATABASE :DBNAME TO grafana_reader;
GRANT USAGE ON SCHEMA public TO grafana_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO grafana_reader;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO grafana_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO grafana_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON SEQUENCES TO grafana_reader;
