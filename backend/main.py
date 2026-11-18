import os
import uuid
import json
import urllib.parse
import urllib.request
import urllib.error
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from threading import Lock

import jwt

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Request,
    status
)

from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer
)

from pydantic import BaseModel, Field
from pwdlib import PasswordHash
from sqlalchemy import create_engine, text

from observability import (
    metrics_middleware,
    metrics_response,
    record_security_event,
)


# ============================================================
# CONFIGURAÇÕES
# ============================================================

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "snowtech")
POSTGRES_USER = os.getenv("POSTGRES_USER", "snowtech")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "snowtech")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"postgresql+psycopg://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://prometheus:9090").rstrip("/")
LOKI_URL = os.getenv("LOKI_URL", "http://loki:3100").rstrip("/")
ALERTMANAGER_URL = os.getenv("ALERTMANAGER_URL", "http://alertmanager:9093").rstrip("/")

JWT_SECRET = os.getenv(
    "JWT_SECRET",
    "ALTERAR_SEGREDO"
)

JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)

MAX_LOGIN_ATTEMPTS = 5
LOCK_MINUTES = 5

LOGIN_RATE_LIMIT = 10
LOGIN_RATE_WINDOW_SECONDS = 60


# ============================================================
# APLICAÇÃO
# ============================================================

app = FastAPI(
    title="SNOWTECH API",
    version="3.0-security"
)

app.middleware("http")(metrics_middleware)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

password_hash = PasswordHash.recommended()

bearer = HTTPBearer(auto_error=False)


# ============================================================
# RATE LIMIT
# ============================================================

login_attempts_by_ip = defaultdict(deque)
login_rate_lock = Lock()


# ============================================================
# MODELOS
# ============================================================

class CadastroRequest(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    # str, em vez de EmailStr, para permitir contas de laboratório .local
    email: str = Field(min_length=3, max_length=255)
    senha: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    senha: str


class PagamentoRequest(BaseModel):
    destinatario_email: str = Field(min_length=3, max_length=255)
    valor: Decimal = Field(gt=0)
    descricao: str | None = Field(
        default=None,
        max_length=255
    )


# ============================================================
# BANCO / TABELAS AUXILIARES
# ============================================================

def garantir_tabelas_seguranca():
    with engine.begin() as conn:

        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS eventos_seguranca (
                id BIGSERIAL PRIMARY KEY,
                usuario_id BIGINT
                    REFERENCES usuarios(id)
                    ON DELETE SET NULL,
                email VARCHAR(255),
                tipo VARCHAR(50) NOT NULL,
                detalhe TEXT,
                ip_origem VARCHAR(64),
                http_status INTEGER,
                severidade VARCHAR(20)
                    NOT NULL DEFAULT 'info',
                criado_em TIMESTAMPTZ
                    NOT NULL DEFAULT NOW()
            )
        """))

        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS
            idx_eventos_seguranca_tipo
            ON eventos_seguranca(tipo)
        """))

        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS
            idx_eventos_seguranca_criado_em
            ON eventos_seguranca(criado_em DESC)
        """))

        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS sessoes_revogadas (
                jti VARCHAR(64) PRIMARY KEY,
                usuario_id BIGINT
                    REFERENCES usuarios(id)
                    ON DELETE CASCADE,
                expira_em TIMESTAMPTZ NOT NULL,
                criado_em TIMESTAMPTZ
                    NOT NULL DEFAULT NOW()
            )
        """))


garantir_tabelas_seguranca()


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def agora_utc():
    return datetime.now(timezone.utc)


def obter_ip_cliente(request: Request) -> str:
    import socket
    import ipaddress

    origem = request.client.host if request.client else "unknown"

    # Confiar no cabeçalho somente quando enviado pelo Nginx.
    try:
        proxies = {
            item[4][0]
            for item in socket.getaddrinfo(
                "nginx", None, type=socket.SOCK_STREAM
            )
        }
    except OSError:
        proxies = set()

    if origem in proxies:
        forwarded = (
            request.headers.get("x-forwarded-for") or ""
        ).strip()

        # O Nginx deve enviar somente um endereço válido.
        if forwarded and "," not in forwarded:
            try:
                return str(ipaddress.ip_address(forwarded))
            except ValueError:
                pass

    return origem


def inserir_evento(
    conn,
    tipo: str,
    email: str | None = None,
    usuario_id: int | None = None,
    detalhe: str | None = None,
    ip_origem: str | None = None,
    http_status: int | None = None,
    severidade: str = "info"
):
    record_security_event(
        tipo=tipo,
        severidade=severidade,
        http_status=http_status,
    )

    conn.execute(
        text("""
            INSERT INTO eventos_seguranca
            (
                usuario_id,
                email,
                tipo,
                detalhe,
                ip_origem,
                http_status,
                severidade
            )
            VALUES
            (
                :usuario_id,
                :email,
                :tipo,
                :detalhe,
                :ip_origem,
                :http_status,
                :severidade
            )
        """),
        {
            "usuario_id": usuario_id,
            "email": email,
            "tipo": tipo,
            "detalhe": detalhe,
            "ip_origem": ip_origem,
            "http_status": http_status,
            "severidade": severidade
        }
    )


def registrar_evento(
    tipo: str,
    email: str | None = None,
    usuario_id: int | None = None,
    detalhe: str | None = None,
    ip_origem: str | None = None,
    http_status: int | None = None,
    severidade: str = "info"
):
    with engine.begin() as conn:
        inserir_evento(
            conn=conn,
            tipo=tipo,
            email=email,
            usuario_id=usuario_id,
            detalhe=detalhe,
            ip_origem=ip_origem,
            http_status=http_status,
            severidade=severidade
        )


def verificar_rate_limit_login(ip: str) -> bool:
    agora = agora_utc().timestamp()
    inicio_janela = agora - LOGIN_RATE_WINDOW_SECONDS

    with login_rate_lock:
        tentativas = login_attempts_by_ip[ip]

        while tentativas and tentativas[0] < inicio_janela:
            tentativas.popleft()

        if len(tentativas) >= LOGIN_RATE_LIMIT:
            return False

        tentativas.append(agora)

    return True


def criar_token(usuario_id: int) -> tuple[str, str, datetime]:
    agora = agora_utc()

    expira = agora + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    jti = str(uuid.uuid4())

    payload = {
        "sub": str(usuario_id),
        "jti": jti,
        "iat": agora,
        "exp": expira
    }

    token = jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

    return token, jti, expira


def token_revogado(jti: str) -> bool:
    with engine.connect() as conn:
        return conn.execute(
            text("""
                SELECT 1
                FROM sessoes_revogadas
                WHERE jti = :jti
                LIMIT 1
            """),
            {"jti": jti}
        ).first() is not None


# ============================================================
# AUTENTICAÇÃO / DEPENDÊNCIAS
# ============================================================

def obter_usuario_atual(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None =
        Depends(bearer)
):
    ip = obter_ip_cliente(request)

    if credentials is None:
        registrar_evento(
            tipo="UNAUTHORIZED_ACCESS",
            detalhe="Requisição sem token de autenticação",
            ip_origem=ip,
            http_status=401,
            severidade="medium"
        )

        raise HTTPException(
            status_code=401,
            detail="Autenticação necessária."
        )

    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM]
        )

        usuario_id = int(payload["sub"])
        jti = payload.get("jti")
        exp = payload.get("exp")

    except (jwt.InvalidTokenError, KeyError, ValueError):
        registrar_evento(
            tipo="INVALID_TOKEN",
            detalhe="Token JWT inválido ou expirado",
            ip_origem=ip,
            http_status=401,
            severidade="medium"
        )

        raise HTTPException(
            status_code=401,
            detail="Token inválido ou expirado."
        )

    if jti and token_revogado(jti):
        registrar_evento(
            tipo="REVOKED_SESSION",
            usuario_id=usuario_id,
            detalhe="Tentativa de uso de sessão revogada",
            ip_origem=ip,
            http_status=401,
            severidade="medium"
        )

        raise HTTPException(
            status_code=401,
            detail="Sessão encerrada."
        )

    with engine.connect() as conn:
        usuario = conn.execute(
            text("""
                SELECT
                    id,
                    nome,
                    email,
                    perfil,
                    saldo,
                    ativo,
                    criado_em
                FROM usuarios
                WHERE id = :id
                LIMIT 1
            """),
            {"id": usuario_id}
        ).mappings().first()

    if not usuario or not usuario["ativo"]:
        raise HTTPException(
            status_code=401,
            detail="Usuário inválido ou inativo."
        )

    resultado = dict(usuario)

    resultado["_jti"] = jti
    resultado["_exp"] = exp

    return resultado


# ============================================================
# ROTAS BÁSICAS
# ============================================================

@app.get("/metrics", include_in_schema=False)
def metrics():
    return metrics_response()



@app.get("/")
def root():
    return {
        "application": "SNOWTECH",
        "service": "api",
        "version": "3.0-security"
    }


@app.get("/api/health")
def health():
    try:
        with engine.connect() as conn:
            database_name = conn.execute(
                text("SELECT current_database()")
            ).scalar_one()

        return {
            "status": "ok",
            "service": "api",
            "application": "SNOWTECH",
            "database": "connected",
            "database_name": database_name
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Banco de dados indisponível."
        )


# ============================================================
# CADASTRO
# ============================================================

@app.post(
    "/api/register",
    status_code=status.HTTP_201_CREATED
)
def register(
    dados: CadastroRequest,
    request: Request
):
    email = _email_valido_laboratorio(dados.email)
    ip = obter_ip_cliente(request)

    with engine.begin() as conn:

        existente = conn.execute(
            text("""
                SELECT id
                FROM usuarios
                WHERE email = :email
                LIMIT 1
            """),
            {"email": email}
        ).first()

        if existente:
            raise HTTPException(
                status_code=409,
                detail="Já existe uma conta com este e-mail."
            )

        hash_senha = password_hash.hash(
            dados.senha
        )

        usuario = conn.execute(
            text("""
                INSERT INTO usuarios
                (
                    nome,
                    email,
                    senha_hash,
                    perfil
                )
                VALUES
                (
                    :nome,
                    :email,
                    :senha_hash,
                    'cliente'
                )
                RETURNING
                    id,
                    nome,
                    email,
                    perfil,
                    saldo
            """),
            {
                "nome": dados.nome.strip(),
                "email": email,
                "senha_hash": hash_senha
            }
        ).mappings().one()

        inserir_evento(
            conn,
            tipo="ACCOUNT_CREATED",
            usuario_id=usuario["id"],
            email=email,
            detalhe="Conta criada",
            ip_origem=ip,
            http_status=201,
            severidade="info"
        )

    return {
        "message": "Usuário cadastrado com sucesso.",
        "usuario": dict(usuario)
    }


# ============================================================
# LOGIN
# ============================================================

@app.post("/api/login")
def login(
    dados: LoginRequest,
    request: Request
):
    email = _email_valido_laboratorio(dados.email)
    ip = obter_ip_cliente(request)

    # ---------------- RATE LIMIT ----------------

    if not verificar_rate_limit_login(ip):

        registrar_evento(
            tipo="RATE_LIMIT_EXCEEDED",
            email=email,
            detalhe="Limite de requisições excedido no login",
            ip_origem=ip,
            http_status=429,
            severidade="high"
        )

        raise HTTPException(
            status_code=429,
            detail=(
                "Muitas tentativas de login. "
                "Tente novamente mais tarde."
            )
        )

    erro_status = None
    erro_detail = None
    resposta = None

    with engine.begin() as conn:

        usuario = conn.execute(
            text("""
                SELECT
                    id,
                    nome,
                    email,
                    senha_hash,
                    perfil,
                    saldo,
                    tentativas_falhas,
                    bloqueado_ate,
                    ativo
                FROM usuarios
                WHERE email = :email
                LIMIT 1
            """),
            {"email": email}
        ).mappings().first()

        # ---------------- USUÁRIO INEXISTENTE ----------------

        if not usuario:

            inserir_evento(
                conn,
                tipo="AUTH_FAILED",
                email=email,
                detalhe="Credenciais inválidas",
                ip_origem=ip,
                http_status=401,
                severidade="medium"
            )

            erro_status = 401
            erro_detail = "E-mail ou senha inválidos."

        # ---------------- USUÁRIO INATIVO ----------------

        elif not usuario["ativo"]:

            inserir_evento(
                conn,
                tipo="AUTH_FAILED",
                usuario_id=usuario["id"],
                email=email,
                detalhe="Conta inativa",
                ip_origem=ip,
                http_status=401,
                severidade="medium"
            )

            erro_status = 401
            erro_detail = "Conta indisponível."

        # ---------------- USUÁRIO BLOQUEADO ----------------

        elif (
            usuario["bloqueado_ate"]
            and usuario["bloqueado_ate"] > agora_utc()
        ):

            inserir_evento(
                conn,
                tipo="AUTH_BLOCKED",
                usuario_id=usuario["id"],
                email=email,
                detalhe="Tentativa de acesso durante bloqueio",
                ip_origem=ip,
                http_status=423,
                severidade="high"
            )

            erro_status = 423
            erro_detail = (
                "Conta temporariamente bloqueada."
            )

        else:

            # ---------------- VERIFICAR SENHA ----------------

            try:
                senha_correta = password_hash.verify(
                    dados.senha,
                    usuario["senha_hash"]
                )
            except Exception:
                senha_correta = False

            if not senha_correta:

                falhas = (
                    usuario["tentativas_falhas"] or 0
                ) + 1

                # ---------------- BLOQUEIO ----------------

                if falhas >= MAX_LOGIN_ATTEMPTS:

                    bloqueado_ate = (
                        agora_utc()
                        + timedelta(minutes=LOCK_MINUTES)
                    )

                    conn.execute(
                        text("""
                            UPDATE usuarios
                            SET
                                tentativas_falhas = 0,
                                bloqueado_ate = :bloqueado_ate,
                                atualizado_em = NOW()
                            WHERE id = :id
                        """),
                        {
                            "id": usuario["id"],
                            "bloqueado_ate": bloqueado_ate
                        }
                    )

                    inserir_evento(
                        conn,
                        tipo="AUTH_BLOCKED",
                        usuario_id=usuario["id"],
                        email=email,
                        detalhe=(
                            "Conta bloqueada após "
                            "sucessivas falhas de autenticação"
                        ),
                        ip_origem=ip,
                        http_status=423,
                        severidade="high"
                    )

                    erro_status = 423
                    erro_detail = (
                        "Conta temporariamente bloqueada "
                        f"por {LOCK_MINUTES} minutos."
                    )

                # ---------------- FALHA NORMAL ----------------

                else:

                    conn.execute(
                        text("""
                            UPDATE usuarios
                            SET
                                tentativas_falhas = :falhas,
                                atualizado_em = NOW()
                            WHERE id = :id
                        """),
                        {
                            "id": usuario["id"],
                            "falhas": falhas
                        }
                    )

                    inserir_evento(
                        conn,
                        tipo="AUTH_FAILED",
                        usuario_id=usuario["id"],
                        email=email,
                        detalhe=(
                            f"Credenciais inválidas "
                            f"({falhas}/{MAX_LOGIN_ATTEMPTS})"
                        ),
                        ip_origem=ip,
                        http_status=401,
                        severidade="medium"
                    )

                    erro_status = 401
                    erro_detail = (
                        "E-mail ou senha inválidos."
                    )

            # ---------------- LOGIN VÁLIDO ----------------

            else:

                conn.execute(
                    text("""
                        UPDATE usuarios
                        SET
                            tentativas_falhas = 0,
                            bloqueado_ate = NULL,
                            atualizado_em = NOW()
                        WHERE id = :id
                    """),
                    {"id": usuario["id"]}
                )

                token, jti, expira = criar_token(
                    usuario["id"]
                )

                inserir_evento(
                    conn,
                    tipo="AUTH_SUCCESS",
                    usuario_id=usuario["id"],
                    email=email,
                    detalhe="Login realizado com sucesso",
                    ip_origem=ip,
                    http_status=200,
                    severidade="info"
                )

                resposta = {
                    "access_token": token,
                    "token_type": "bearer",
                    "expires_at": expira,
                    "usuario": {
                        "id": usuario["id"],
                        "nome": usuario["nome"],
                        "email": usuario["email"],
                        "perfil": usuario["perfil"],
                        "saldo": usuario["saldo"]
                    }
                }

    if erro_status:
        raise HTTPException(
            status_code=erro_status,
            detail=erro_detail
        )

    return resposta


# ============================================================
# LOGOUT / SESSÃO
# ============================================================

@app.post("/api/logout")
def logout(
    request: Request,
    usuario=Depends(obter_usuario_atual)
):
    ip = obter_ip_cliente(request)

    jti = usuario.get("_jti")
    exp = usuario.get("_exp")

    if jti and exp:

        expira_em = datetime.fromtimestamp(
            exp,
            tz=timezone.utc
        )

        with engine.begin() as conn:

            conn.execute(
                text("""
                    INSERT INTO sessoes_revogadas
                    (
                        jti,
                        usuario_id,
                        expira_em
                    )
                    VALUES
                    (
                        :jti,
                        :usuario_id,
                        :expira_em
                    )
                    ON CONFLICT (jti) DO NOTHING
                """),
                {
                    "jti": jti,
                    "usuario_id": usuario["id"],
                    "expira_em": expira_em
                }
            )

            inserir_evento(
                conn,
                tipo="LOGOUT",
                usuario_id=usuario["id"],
                email=usuario["email"],
                detalhe="Sessão encerrada",
                ip_origem=ip,
                http_status=200,
                severidade="info"
            )

    return {
        "message": "Sessão encerrada com sucesso."
    }


# ============================================================
# DADOS DO CLIENTE
# ============================================================

@app.get("/api/me")
def me(
    usuario=Depends(obter_usuario_atual)
):
    return {
        "id": usuario["id"],
        "nome": usuario["nome"],
        "email": usuario["email"],
        "perfil": usuario["perfil"],
        "saldo": usuario["saldo"],
        "ativo": usuario["ativo"],
        "criado_em": usuario["criado_em"]
    }


@app.get("/api/wallet")
def wallet(
    usuario=Depends(obter_usuario_atual)
):
    return {
        "usuario_id": usuario["id"],
        "nome": usuario["nome"],
        "saldo": usuario["saldo"],
        "moeda": "BRL"
    }


# ============================================================
# PAGAMENTOS
# ============================================================

@app.post(
    "/api/payments",
    status_code=status.HTTP_201_CREATED
)
def payment(
    dados: PagamentoRequest,
    usuario=Depends(obter_usuario_atual)
):
    destinatario_email = _email_valido_laboratorio(dados.destinatario_email)

    if destinatario_email == usuario["email"]:
        raise HTTPException(
            status_code=400,
            detail="Não é possível transferir para a própria conta."
        )

    with engine.begin() as conn:

        remetente = conn.execute(
            text("""
                SELECT
                    id,
                    nome,
                    email,
                    saldo
                FROM usuarios
                WHERE id = :id
                FOR UPDATE
            """),
            {"id": usuario["id"]}
        ).mappings().one()

        destinatario = conn.execute(
            text("""
                SELECT
                    id,
                    nome,
                    email,
                    saldo
                FROM usuarios
                WHERE email = :email
                  AND ativo = TRUE
                FOR UPDATE
            """),
            {"email": destinatario_email}
        ).mappings().first()

        if not destinatario:
            raise HTTPException(
                status_code=404,
                detail="Destinatário não encontrado."
            )

        valor = dados.valor

        if remetente["saldo"] < valor:
            raise HTTPException(
                status_code=400,
                detail="Saldo insuficiente."
            )

        conn.execute(
            text("""
                UPDATE usuarios
                SET
                    saldo = saldo - :valor,
                    atualizado_em = NOW()
                WHERE id = :id
            """),
            {
                "valor": valor,
                "id": remetente["id"]
            }
        )

        conn.execute(
            text("""
                UPDATE usuarios
                SET
                    saldo = saldo + :valor,
                    atualizado_em = NOW()
                WHERE id = :id
            """),
            {
                "valor": valor,
                "id": destinatario["id"]
            }
        )

        transacao = conn.execute(
            text("""
                INSERT INTO transacoes
                (
                    remetente_id,
                    destinatario_id,
                    valor,
                    descricao,
                    status
                )
                VALUES
                (
                    :remetente_id,
                    :destinatario_id,
                    :valor,
                    :descricao,
                    'aprovada'
                )
                RETURNING
                    id,
                    valor,
                    descricao,
                    status,
                    criado_em
            """),
            {
                "remetente_id": remetente["id"],
                "destinatario_id": destinatario["id"],
                "valor": valor,
                "descricao": (
                    dados.descricao
                    or "Pagamento SNOWTECH"
                )
            }
        ).mappings().one()

    return {
        "message": "Pagamento realizado com sucesso.",
        "transacao": dict(transacao)
    }


# ============================================================
# TRANSAÇÕES
# ============================================================

@app.get("/api/transactions")
def transactions(
    usuario=Depends(obter_usuario_atual)
):
    with engine.connect() as conn:

        linhas = conn.execute(
            text("""
                SELECT
                    t.id,
                    t.valor,
                    t.descricao,
                    t.status,
                    t.criado_em,

                    CASE
                        WHEN t.remetente_id = :usuario_id
                        THEN 'enviada'
                        ELSE 'recebida'
                    END AS tipo,

                    ur.nome AS remetente_nome,
                    ur.email AS remetente_email,

                    ud.nome AS destinatario_nome,
                    ud.email AS destinatario_email

                FROM transacoes t

                JOIN usuarios ur
                    ON ur.id = t.remetente_id

                JOIN usuarios ud
                    ON ud.id = t.destinatario_id

                WHERE
                    t.remetente_id = :usuario_id
                    OR
                    t.destinatario_id = :usuario_id

                ORDER BY t.criado_em DESC
            """),
            {"usuario_id": usuario["id"]}
        ).mappings().all()

    return {
        "total": len(linhas),
        "transacoes": [
            dict(linha)
            for linha in linhas
        ]
    }


# ============================================================
# SEGURANÇA DO CLIENTE
# ============================================================

@app.get("/api/security/activity")
def security_activity(
    usuario=Depends(obter_usuario_atual)
):
    with engine.connect() as conn:

        eventos = conn.execute(
            text("""
                SELECT
                    id,
                    tipo,
                    detalhe,
                    ip_origem,
                    http_status,
                    severidade,
                    criado_em
                FROM eventos_seguranca
                WHERE usuario_id = :usuario_id
                ORDER BY criado_em DESC
                LIMIT 50
            """),
            {"usuario_id": usuario["id"]}
        ).mappings().all()

    return {
        "total": len(eventos),
        "eventos": [
            dict(evento)
            for evento in eventos
        ]
    }


@app.get("/api/security/sessions")
def security_sessions(
    usuario=Depends(obter_usuario_atual)
):
    exp = usuario.get("_exp")

    expira_em = None

    if exp:
        expira_em = datetime.fromtimestamp(
            exp,
            tz=timezone.utc
        )

    return {
        "status": "ativa",
        "metodo": "JWT Bearer",
        "usuario": usuario["email"],
        "perfil": usuario["perfil"],
        "expira_em": expira_em
    }


# ============================================================
# CONTROLE DE PERFIL / COLABORADOR
# ============================================================

@app.get("/api/internal/security-test")
def internal_security_test(
    request: Request,
    usuario=Depends(obter_usuario_atual)
):
    ip = obter_ip_cliente(request)

    if usuario["perfil"] != "colaborador":

        registrar_evento(
            tipo="FORBIDDEN_ACCESS",
            usuario_id=usuario["id"],
            email=usuario["email"],
            detalhe=(
                "Cliente tentou acessar recurso "
                "restrito ao colaborador"
            ),
            ip_origem=ip,
            http_status=403,
            severidade="high"
        )

        raise HTTPException(
            status_code=403,
            detail=(
                "Acesso permitido apenas "
                "para colaboradores."
            )
        )

    return {
        "status": "ok",
        "message": (
            "Acesso interno autorizado."
        ),
        "usuario": usuario["email"],
        "perfil": usuario["perfil"]
    }


@app.get("/api/internal/security-legacy")
def internal_security(
    request: Request,
    usuario=Depends(obter_usuario_atual)
):
    ip = obter_ip_cliente(request)

    if usuario["perfil"] != "colaborador":

        registrar_evento(
            tipo="FORBIDDEN_ACCESS",
            usuario_id=usuario["id"],
            email=usuario["email"],
            detalhe=(
                "Acesso negado ao painel "
                "interno de segurança"
            ),
            ip_origem=ip,
            http_status=403,
            severidade="high"
        )

        raise HTTPException(
            status_code=403,
            detail=(
                "Acesso permitido apenas "
                "para colaboradores."
            )
        )

    with engine.connect() as conn:

        resumo = conn.execute(
            text("""
                SELECT
                    COUNT(*) AS total_eventos,

                    COUNT(*) FILTER (
                        WHERE tipo = 'AUTH_FAILED'
                    ) AS falhas_login,

                    COUNT(*) FILTER (
                        WHERE tipo = 'AUTH_BLOCKED'
                    ) AS bloqueios,

                    COUNT(*) FILTER (
                        WHERE tipo = 'RATE_LIMIT_EXCEEDED'
                    ) AS rate_limits,

                    COUNT(*) FILTER (
                        WHERE tipo = 'FORBIDDEN_ACCESS'
                    ) AS acessos_negados

                FROM eventos_seguranca
            """)
        ).mappings().one()

        eventos = conn.execute(
            text("""
                SELECT
                    id,
                    email,
                    tipo,
                    detalhe,
                    ip_origem,
                    http_status,
                    severidade,
                    criado_em
                FROM eventos_seguranca
                ORDER BY criado_em DESC
                LIMIT 100
            """)
        ).mappings().all()

    return {
        "resumo": dict(resumo),
        "eventos": [
            dict(evento)
            for evento in eventos
        ]
    }


# ============================================================
# SNOWINN — API INTERNA DE SEGURANÇA E GOVERNANÇA
# ============================================================

class RiskCreateRequest(BaseModel):
    nome: str = Field(min_length=3, max_length=255)
    categoria: str = Field(default="Operacional", max_length=80)
    probabilidade: int = Field(ge=1, le=5)
    impacto: int = Field(ge=1, le=5)
    tratamento: str = Field(default="Mitigar", max_length=40)
    probabilidade_residual: int | None = Field(default=None, ge=1, le=5)
    impacto_residual: int | None = Field(default=None, ge=1, le=5)
    detalhes: str | None = None


def _email_valido_laboratorio(value: str) -> str:
    value = (value or "").strip().lower()
    if "@" not in value or " " in value or value.startswith("@") or value.endswith("@"):
        raise HTTPException(status_code=422, detail="E-mail inválido.")
    return value


def _internal_user(request: Request, usuario=Depends(obter_usuario_atual)):
    if usuario["perfil"] != "colaborador":
        registrar_evento(
            tipo="FORBIDDEN_ACCESS",
            usuario_id=usuario["id"],
            email=usuario["email"],
            detalhe="Acesso negado ao painel interno SNOWINN",
            ip_origem=obter_ip_cliente(request),
            http_status=403,
            severidade="high",
        )
        raise HTTPException(status_code=403, detail="Acesso permitido apenas para colaboradores.")
    return usuario


def _json_get(url: str, timeout: float = 2.5):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _prom_query(query: str):
    url = PROMETHEUS_URL + "/api/v1/query?" + urllib.parse.urlencode({"query": query})
    data = _json_get(url)
    try:
        result = data["data"]["result"]
        if not result:
            return None
        return float(result[0]["value"][1])
    except Exception:
        return None


def _round_or_none(value, digits=2):
    if value is None:
        return None
    try:
        return round(float(value), digits)
    except Exception:
        return None


def _severity_rank(value: str | None) -> int:
    return {"critical": 5, "high": 4, "medium": 3, "warning": 3, "low": 2, "info": 1}.get(str(value or "").lower(), 0)


def _alertmanager_alerts():
    data = _json_get(ALERTMANAGER_URL + "/api/v2/alerts")
    return data if isinstance(data, list) else []


def _metric_snapshot():
    availability = _prom_query('avg_over_time(up{job="snowtech-api"}[15m]) * 100')
    if availability is None:
        up_now = _prom_query('up{job="snowtech-api"}')
        availability = None if up_now is None else up_now * 100

    p95 = _prom_query('histogram_quantile(0.95, sum by (le) (rate(snowtech_http_request_duration_seconds_bucket[5m]))) * 1000')
    req_s = _prom_query('sum(rate(snowtech_http_requests_total[5m]))')
    containers = _prom_query('count(container_last_seen{image!="",container_label_com_docker_compose_project="snowinn-project-docker-binariotech"})')
    if containers is None:
        containers = _prom_query('count(container_last_seen{image!=""})')
    cpu = _prom_query('100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])))')
    memory = _prom_query('100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)')
    storage = _prom_query('100 * (1 - node_filesystem_avail_bytes{mountpoint="/",fstype!~"tmpfs|overlay"} / node_filesystem_size_bytes{mountpoint="/",fstype!~"tmpfs|overlay"})')

    return {
        "availability_pct": _round_or_none(availability, 2),
        "p95_ms": _round_or_none(p95, 2),
        "requests_per_second": _round_or_none(req_s, 4),
        "active_containers": None if containers is None else int(round(containers)),
        "cpu_pct": _round_or_none(cpu, 2),
        "memory_pct": _round_or_none(memory, 2),
        "storage_pct": _round_or_none(storage, 2),
    }


def _db_incident_summary():
    with engine.connect() as conn:
        open_count = conn.execute(text("SELECT COUNT(*) FROM incidentes WHERE status = 'open'" )).scalar_one()
        rows = conn.execute(text("""
            SELECT id, titulo, severidade, status, ocorreu_em, detectado_em, recuperado_em, criado_em
            FROM incidentes
            WHERE id >= 1
            ORDER BY COALESCE(detectado_em, criado_em) DESC
            LIMIT 50
        """)).mappings().all()

    mttd_values = []
    mttr_values = []
    incidents = []
    for r in rows:
        d = dict(r)
        if d.get("ocorreu_em") and d.get("detectado_em"):
            mttd_values.append((d["detectado_em"] - d["ocorreu_em"]).total_seconds())
        if d.get("detectado_em") and d.get("recuperado_em"):
            mttr_values.append((d["recuperado_em"] - d["detectado_em"]).total_seconds())
        incidents.append({
            "id": d.get("id"),
            "title": d.get("titulo"),
            "severity": d.get("severidade"),
            "status": d.get("status"),
            "occurred_at": d.get("ocorreu_em"),
            "detected_at": d.get("detectado_em"),
            "recovered_at": d.get("recuperado_em"),
        })
    return {
        "open_incidents": int(open_count),
        "mttd_seconds": None if not mttd_values else round(sum(mttd_values) / len(mttd_values), 2),
        "mttr_seconds": None if not mttr_values else round(sum(mttr_values) / len(mttr_values), 2),
        "incidents": incidents,
    }


def _risk_rows():
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT id, nome, categoria, probabilidade, impacto, nivel, tratamento,
                   probabilidade_residual, impacto_residual, status, detalhes, criado_em
            FROM riscos
            ORDER BY (probabilidade * impacto) DESC, criado_em DESC
            LIMIT 50
        """)).mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        score = int(d["probabilidade"] * d["impacto"])
        residual = None
        if d.get("probabilidade_residual") and d.get("impacto_residual"):
            residual = int(d["probabilidade_residual"] * d["impacto_residual"])
        out.append({
            "id": d["id"],
            "name": d["nome"],
            "category": d["categoria"],
            "probability": d["probabilidade"],
            "impact": d["impacto"],
            "score": score,
            "level": d["nivel"],
            "residual": residual,
            "treatment": d["tratamento"],
            "status": d["status"],
            "details": d.get("detalhes"),
        })
    return out


def _payment_success_pct():
    with engine.connect() as conn:
        row = conn.execute(text("""
            SELECT COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE status='aprovada') AS approved
            FROM transacoes
        """)).mappings().one()
    if not row["total"]:
        return None
    return round((row["approved"] / row["total"]) * 100, 2)


def _security_db_events(limit=60):
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT id, email, tipo, detalhe, ip_origem, http_status, severidade, criado_em
            FROM eventos_seguranca
            WHERE criado_em >= TIMESTAMPTZ '2026-11-07 16:00:00+00'
            ORDER BY criado_em DESC
            LIMIT :limit
        """), {"limit": limit}).mappings().all()
    events = []
    for r in rows:
        d = dict(r)
        events.append({
            "id": d["id"],
            "timestamp": d["criado_em"],
            "name": d["tipo"],
            "type": d["tipo"],
            "category": "Autenticação" if d["tipo"].startswith("AUTH") else "Segurança",
            "source": "FastAPI / PostgreSQL",
            "severity": d["severidade"],
            "status": "Registrado",
            "summary": d.get("detalhe") or d["tipo"],
            "http_status": d.get("http_status"),
            "ip": d.get("ip_origem"),
            "email": d.get("email"),
        })
    return events


def _security_alert_events():
    events = []
    for a in _alertmanager_alerts():
        labels = a.get("labels") or {}
        ann = a.get("annotations") or {}
        status_obj = a.get("status") or {}
        state = "firing" if status_obj.get("state") == "active" else status_obj.get("state", "active")
        events.append({
            "timestamp": a.get("startsAt"),
            "name": labels.get("alertname", "Prometheus alert"),
            "type": labels.get("alertname", "ALERT"),
            "category": labels.get("category", "Monitoramento"),
            "source": "Prometheus / Alertmanager",
            "severity": labels.get("severity", "warning"),
            "status": state,
            "summary": ann.get("summary") or ann.get("description") or "Alerta técnico",
        })
    return events


@app.get("/api/internal/overview")
def internal_overview(request: Request, usuario=Depends(_internal_user)):
    metrics = _metric_snapshot()
    incidents = _db_incident_summary()
    risks = _risk_rows()
    alerts = _alertmanager_alerts()
    security_events = _security_db_events(15)
    highest = risks[0] if risks else None

    attention = []
    if metrics.get("availability_pct") is None:
        attention.append("Sem confirmação de disponibilidade: telemetria da API não disponível")
    if metrics.get("availability_pct") is not None and metrics["availability_pct"] < 99:
        attention.append("Disponibilidade abaixo da meta de 99%")
    if metrics.get("p95_ms") is not None and metrics["p95_ms"] > 500:
        attention.append("Latência P95 acima de 500 ms")
    if alerts:
        attention.append(f"{len(alerts)} alerta(s) ativo(s)")
    if incidents["open_incidents"]:
        attention.append(f"{incidents['open_incidents']} incidente(s) aberto(s)")
    if highest and highest["score"] >= 10:
        attention.append("Risco alto em acompanhamento")

    action = "Todos os KPIs coletáveis estão dentro das metas atuais."
    level = "normal"
    status_text = "Operacional"
    if attention:
        level = "warning"
        status_text = "Atenção"
        action = "Priorize a análise do incidente/alerta aberto, valide recuperação e acompanhe disponibilidade, latência e risco residual."

    return {
        **metrics,
        "environment_status": status_text,
        "active_alerts": len(alerts),
        "open_incidents": incidents["open_incidents"],
        "highest_risk": highest,
        "attention_items": attention,
        "security_recent": {
            "auth_failures": sum(1 for e in security_events if e.get("type") == "AUTH_FAILED"),
            "blocked": sum(1 for e in security_events if e.get("type") == "AUTH_BLOCKED"),
            "rate_limits": sum(1 for e in security_events if e.get("type") == "RATE_LIMIT_EXCEEDED"),
        },
        "recent_activity": security_events[:8],
        "action_level": level,
        "action": action,
    }


@app.get("/api/internal/monitoring")
def internal_monitoring(request: Request, usuario=Depends(_internal_user)):
    metrics = _metric_snapshot()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "Operacional"
    except Exception:
        db_status = "Indisponível"

    # Ausência de amostra não prova indisponibilidade nem operação normal.
    availability = metrics.get("availability_pct")
    api_status = "Desconhecido" if availability is None else ("Indisponível" if availability == 0 else "Operacional")
    infra_status = "Desconhecido" if metrics.get("active_containers") is None else "Operacional"
    if metrics.get("active_containers") is not None and metrics["active_containers"] < 8:
        infra_status = "Atenção"

    action = "Infraestrutura sem desvio crítico detectado."
    level = "normal"
    if api_status != "Operacional" or db_status != "Operacional" or infra_status != "Operacional":
        action = "Verifique targets do Prometheus, estado dos containers e logs no Loki."
        level = "warning"
    elif metrics.get("p95_ms") is not None and metrics["p95_ms"] > 500:
        action = "Investigue a elevação da latência P95 e correlacione com CPU, memória, req/s e logs."
        level = "warning"

    return {
        **metrics,
        "api_status": api_status,
        "database_status": db_status,
        "infrastructure_status": infra_status,
        "grafana_embed_url": "/grafana/d/snowinn-studio/snowinn-studio-security-operations?orgId=1&kiosk=tv&refresh=15s",
        "action_level": level,
        "action": action,
    }


@app.get("/api/internal/security")
def internal_security_recovered(request: Request, usuario=Depends(_internal_user)):
    events = _security_alert_events() + _security_db_events(80)
    events.sort(key=lambda x: str(x.get("timestamp") or ""), reverse=True)
    attention = [e for e in events if _severity_rank(e.get("severity")) >= 3]
    highest = max((e.get("severity") for e in events), key=_severity_rank, default="N/A")
    return {
        "detected_events": len(events),
        "needs_attention": len(attention),
        "highest_severity": highest,
        "events": events[:100],
        "action_level": "warning" if attention else "normal",
        "action": "Priorize eventos de maior severidade e correlacione a origem técnica com logs, métricas e incidentes." if attention else "Nenhum evento de severidade elevada exige triagem imediata.",
    }


@app.get("/api/internal/incidents")
def internal_incidents(request: Request, usuario=Depends(_internal_user)):
    data = _db_incident_summary()
    return {
        **data,
        "action_level": "warning" if data["open_incidents"] else "normal",
        "action": "Acompanhe o incidente aberto até a recuperação, registre o encerramento e calcule o MTTR." if data["open_incidents"] else "Nenhum incidente aberto no momento.",
    }


@app.get("/api/internal/governance")
def internal_governance(request: Request, usuario=Depends(_internal_user)):
    metrics = _metric_snapshot()
    incidents = _db_incident_summary()
    risks = _risk_rows()
    success = _payment_success_pct()

    with engine.connect() as conn:
        kr = conn.execute(text("""
            SELECT
              COUNT(*) FILTER (WHERE tipo='AUTH_FAILED' AND criado_em >= NOW() - INTERVAL '5 minutes') AS auth_failed,
              COUNT(*) FILTER (WHERE tipo IN ('UNAUTHORIZED_ACCESS','FORBIDDEN_ACCESS') AND criado_em >= NOW() - INTERVAL '5 minutes') AS unauthorized,
              COUNT(*) FILTER (WHERE tipo='RATE_LIMIT_EXCEEDED' AND criado_em >= NOW() - INTERVAL '5 minutes') AS rate_limits
            FROM eventos_seguranca
        """)).mappings().one()

    five_xx = _prom_query('(sum(increase(snowtech_http_requests_total{status=~"5.."}[10m]))) or on() (0 * sum(increase(snowtech_http_requests_total[10m])))')

    kpis = [
        {"name": "Disponibilidade da API", "value": "N/A" if metrics["availability_pct"] is None else f"{metrics['availability_pct']:.2f}%", "target": ">= 99%"},
        {"name": "Latência P95", "value": "N/A" if metrics["p95_ms"] is None else f"{metrics['p95_ms']:.2f} ms", "target": "<= 500 ms"},
        {"name": "Sucesso de pagamentos", "value": "N/A" if success is None else f"{success:.2f}%", "target": ">= 98%"},
        {"name": "MTTD", "value": "N/A" if incidents["mttd_seconds"] is None else f"{incidents['mttd_seconds']:.2f} s", "target": "<= 60 s"},
        {"name": "MTTR", "value": "N/A" if incidents["mttr_seconds"] is None else f"{incidents['mttr_seconds']:.2f} s", "target": "<= 300 s"},
    ]
    kris = [
        {"name": "Falhas de autenticação / 5 min", "value": int(kr["auth_failed"]), "status": "Atenção" if kr["auth_failed"] >= 5 else "Normal"},
        {"name": "Acessos não autorizados / 5 min", "value": int(kr["unauthorized"]), "status": "Atenção" if kr["unauthorized"] else "Normal"},
        {"name": "Rate limits / 5 min", "value": int(kr["rate_limits"]), "status": "Atenção" if kr["rate_limits"] else "Normal"},
        {"name": "Erros HTTP 5xx / 10 min", "value": "N/A" if five_xx is None else int(round(five_xx)), "status": "N/A" if five_xx is None else ("Atenção" if five_xx >= 3 else "Normal")},
        {"name": "Incidentes críticos abertos", "value": sum(1 for i in incidents["incidents"] if i["status"] == "open" and str(i["severity"]).lower() == "critical"), "status": "Normal"},
    ]

    attention = any(r["score"] >= 10 and r["status"] == "open" for r in risks)
    return {
        "kpis": kpis,
        "kris": kris,
        "risks": risks,
        "action_level": "warning" if attention else "normal",
        "action": "Acompanhe riscos altos e valide se o tratamento reduz probabilidade, impacto e indicadores técnicos." if attention else "Não há risco alto aberto exigindo ação imediata.",
    }


@app.post("/api/internal/risks", status_code=201)
def create_internal_risk(dados: RiskCreateRequest, request: Request, usuario=Depends(_internal_user)):
    score = dados.probabilidade * dados.impacto
    if score >= 15:
        nivel = "Crítico"
    elif score >= 10:
        nivel = "Alto"
    elif score >= 5:
        nivel = "Médio"
    else:
        nivel = "Baixo"
    with engine.begin() as conn:
        row = conn.execute(text("""
            INSERT INTO riscos
              (nome, categoria, probabilidade, impacto, nivel, tratamento,
               probabilidade_residual, impacto_residual, status, detalhes)
            VALUES
              (:nome, :categoria, :probabilidade, :impacto, :nivel, :tratamento,
               :prob_res, :impacto_res, 'open', :detalhes)
            RETURNING id
        """), {
            "nome": dados.nome.strip(), "categoria": dados.categoria.strip(),
            "probabilidade": dados.probabilidade, "impacto": dados.impacto,
            "nivel": nivel, "tratamento": dados.tratamento.strip(),
            "prob_res": dados.probabilidade_residual, "impacto_res": dados.impacto_residual,
            "detalhes": dados.detalhes,
        }).scalar_one()
    return {"id": row, "score": score, "level": nivel}

# SNOWINN Studio: endpoints adicionais protegidos por RBAC existente.
from studio_extensions import install_studio_routes
install_studio_routes(app, engine, _internal_user, PROMETHEUS_URL, LOKI_URL, ALERTMANAGER_URL)

# SNOWINN Real-Time: análise autenticada, sem snapshots históricos.
from live_analysis import install_live_analysis
install_live_analysis(app, engine, _internal_user, PROMETHEUS_URL, LOKI_URL, ALERTMANAGER_URL)

# SNOWINN-RETESTE-REAL-V2


# R3_14_TESTE_LATENCIA
# Rota temporaria para teste academico controlado.
@app.get("/api/lab/teste15-latencia", include_in_schema=False)
async def teste15_latencia():
    import asyncio
    await asyncio.sleep(1.0)
    return {"status": "ok", "teste": "latencia_controlada"}
