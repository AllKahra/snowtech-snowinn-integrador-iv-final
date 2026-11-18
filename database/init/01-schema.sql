CREATE TABLE IF NOT EXISTS usuarios (
    id BIGSERIAL PRIMARY KEY,

    nome VARCHAR(120) NOT NULL,

    email VARCHAR(255) NOT NULL UNIQUE,

    senha_hash TEXT NOT NULL,

    perfil VARCHAR(20) NOT NULL DEFAULT 'cliente'
        CHECK (perfil IN ('cliente', 'colaborador')),

    saldo NUMERIC(14,2) NOT NULL DEFAULT 1000.00
        CHECK (saldo >= 0),

    tentativas_falhas INTEGER NOT NULL DEFAULT 0,

    bloqueado_ate TIMESTAMPTZ,

    ativo BOOLEAN NOT NULL DEFAULT TRUE,

    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


CREATE TABLE IF NOT EXISTS transacoes (
    id BIGSERIAL PRIMARY KEY,

    remetente_id BIGINT NOT NULL
        REFERENCES usuarios(id),

    destinatario_id BIGINT NOT NULL
        REFERENCES usuarios(id),

    valor NUMERIC(14,2) NOT NULL
        CHECK (valor > 0),

    descricao VARCHAR(255),

    status VARCHAR(20) NOT NULL DEFAULT 'aprovada'
        CHECK (status IN ('aprovada', 'recusada', 'pendente')),

    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (remetente_id <> destinatario_id)
);


CREATE INDEX IF NOT EXISTS idx_usuarios_email
ON usuarios(email);


CREATE INDEX IF NOT EXISTS idx_transacoes_remetente
ON transacoes(remetente_id);


CREATE INDEX IF NOT EXISTS idx_transacoes_destinatario
ON transacoes(destinatario_id);


CREATE INDEX IF NOT EXISTS idx_transacoes_criado_em
ON transacoes(criado_em);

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
