import datetime as dt
import re
import secrets
import string

import bcrypt
import jwt

from app.config import settings

# sem 0/O, 1/l/I: a senha provisória é lida em voz alta ou copiada de uma tela
_ALFABETO = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def erro_de_politica(senha: str) -> str | None:
    if len(senha) < 8:
        return "A nova senha precisa ter ao menos 8 caracteres"
    if len(senha.encode()) > 72:  # limite do bcrypt
        return "A nova senha pode ter no máximo 72 caracteres"
    if not any(c.isalpha() for c in senha) or not any(c.isdigit() for c in senha):
        return "A nova senha precisa ter letras e números"
    return None


_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def erro_de_email(email: str | None) -> str | None:
    if not (email or "").strip():
        return "Informe o e-mail"
    if not _EMAIL.match(email.strip()) or len(email.strip()) > 254:
        return "E-mail inválido"
    return None


def gerar_senha_provisoria() -> str:
    while True:
        senha = "".join(secrets.choice(_ALFABETO) for _ in range(10))
        if (
            any(c in string.ascii_lowercase for c in senha)
            and any(c in string.ascii_uppercase for c in senha)
            and any(c.isdigit() for c in senha)
        ):
            return senha


def hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()


def conferir_senha(senha: str, hashed: str) -> bool:
    if not hashed:
        return False
    try:
        return bcrypt.checkpw(senha.encode(), hashed.encode())
    except ValueError:
        return False


def criar_token(sub: str, role: str) -> str:
    agora = dt.datetime.now(dt.timezone.utc)
    payload = {
        "sub": sub,
        "role": role,
        "iat": agora,
        "exp": agora + dt.timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def ler_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
