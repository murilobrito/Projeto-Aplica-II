from fastapi import Depends, Header, HTTPException, status
from sqlmodel import Session

from app.database import get_session
from app.identidade import get_identidade
from app.models import Cooperativa, Usuario

_NAO_AUTORIZADO = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Token ausente ou inválido",
    headers={"WWW-Authenticate": "Bearer"},
)


def _usuario_do_cabecalho(authorization: str | None, session: Session) -> Usuario | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    usuario = get_identidade().usuario_do_token(authorization.split(" ", 1)[1].strip(), session)
    if usuario is None or not usuario.active:
        return None
    # cooperativa desativada = ninguém dela entra (o admin da plataforma não tem cooperativa)
    if usuario.cooperativa_id is not None:
        coop = session.get(Cooperativa, usuario.cooperativa_id)
        if coop is not None and not coop.ativa:
            return None
    return usuario


def usuario_livre(
    authorization: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> Usuario:
    """Quem está logado, mesmo com a senha provisória ainda por trocar.
    Só as rotas de conta (ver quem sou, trocar a senha) usam esta."""
    usuario = _usuario_do_cabecalho(authorization, session)
    if usuario is None:
        raise _NAO_AUTORIZADO
    return usuario


def usuario_atual(usuario: Usuario = Depends(usuario_livre)) -> Usuario:
    if usuario.trocar_senha:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Troque a senha provisória para continuar",
        )
    return usuario


def usuario_opcional(
    authorization: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> Usuario | None:
    """Como usuario_atual, mas não falha se não houver token.
    Usado na captura, que é pública (ver CapturaPage.tsx)."""
    usuario = _usuario_do_cabecalho(authorization, session)
    return None if usuario is None or usuario.trocar_senha else usuario


def exige_papel(*papeis: str):
    """Dependência para proteger rotas por papel (ex.: só gerente/coordenador)."""

    def _checar(usuario: Usuario = Depends(usuario_atual)) -> Usuario:
        if usuario.role not in papeis:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Seu perfil não tem acesso a este recurso",
            )
        return usuario

    return _checar

def coop_do_escopo(usuario: Usuario, cooperativa_id: int | None = None) -> int | None:
    """Em qual cooperativa esta requisição pode mexer.

    - Gerente, coordenador e catador: sempre a própria, não importa o que mandarem.
    - Admin (equipe EcoTriall): todas (None) ou a que ele pedir com ?cooperativa_id=.
    Toda consulta de dados de cooperativa DEVE passar por aqui.
    """
    if usuario.role == "admin":
        return cooperativa_id
    if usuario.cooperativa_id is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Usuário sem cooperativa")
    return usuario.cooperativa_id