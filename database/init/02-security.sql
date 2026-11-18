CREATE TABLE IF NOT EXISTS eventos_seguranca (
    id BIGSERIAL PRIMARY KEY,
    usuario_id BIGINT REFERENCES usuarios(id) ON DELETE SET NULL,
    email VARCHAR(255),
    tipo VARCHAR(50) NOT NULL,
    detalhe TEXT,
    ip_origem VARCHAR(64),
    http_status INTEGER,
    severidade VARCHAR(20) NOT NULL DEFAULT 'info',
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_eventos_seguranca_tipo
ON eventos_seguranca(tipo);

CREATE INDEX IF NOT EXISTS idx_eventos_seguranca_criado_em
ON eventos_seguranca(criado_em DESC);

CREATE INDEX IF NOT EXISTS idx_eventos_seguranca_usuario
ON eventos_seguranca(usuario_id);


CREATE TABLE IF NOT EXISTS sessoes_revogadas (
    jti VARCHAR(64) PRIMARY KEY,
    usuario_id BIGINT REFERENCES usuarios(id) ON DELETE CASCADE,
    expira_em TIMESTAMPTZ NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_sessoes_revogadas_usuario
ON sessoes_revogadas(usuario_id);

CREATE INDEX IF NOT EXISTS idx_sessoes_revogadas_expira
ON sessoes_revogadas(expira_em);
