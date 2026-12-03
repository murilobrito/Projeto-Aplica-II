from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import func, or_
from sqlmodel import Session, select

from app.database import get_session
from app.deps import usuario_atual, usuario_livre
from app.identidade import get_identidade
from app.models import Cooperativa, Usuario
from app.schemas import LoginIn, LoginOut, PerfilPatch, RefreshIn, RefreshOut, TrocarSenhaIn, UserOut
from app.security import erro_de_email, erro_de_politica

router = APIRouter(prefix="/auth", tags=["auth"])


def para_userout(u: Usuario, session: Session) -> UserOut:
    coop = session.get(Cooperativa, u.cooperativa_id) if u.cooperativa_id else None
    return UserOut(
        name=u.name,
        loginId=u.login_id,
        email=u.email,
        role=u.role,
        cooperativaId=u.cooperativa_id,
        cooperativa=coop.razao if coop else None,
        precisaTrocarSenha=u.trocar_senha,
        phone=u.phone,
        criadoEm=u.criado_em,
    )


@router.post("/login", response_model=LoginOut)
def login(dados: LoginIn, session: Session = Depends(get_session)):
    ident = dados.identifier.strip().lower()
    candidatos = session.exec(
        select(Usuario).where(or_(func.lower(Usuario.login_id) == ident, func.lower(Usuario.email) == ident))
    ).all()

    identidade = get_identidade()
    usuario = sessao = None
    # o e-mail de contato não é único: tenta cada cadastro que o usa até a senha bater
    for candidato in candidatos:
        if not candidato.active:
            continue
        sessao = identidade.entrar(candidato, dados.password)
        if sessao:
            usuario = candidato
            break
    if usuario is None or sessao is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail/ID ou senha incorretos",
        )

    coop = session.get(Cooperativa, usuario.cooperativa_id) if usuario.cooperativa_id else None
    if coop is not None and not coop.ativa:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cooperativa desativada. Fale com a equipe EcoTriall.",
        )
    return LoginOut(user=para_userout(usuario, session), token=sessao.token, refreshToken=sessao.refresh_token)


@router.post("/refresh", response_model=RefreshOut)
def renovar_sessao(dados: RefreshIn):
    """Troca o refresh token por um access token novo (o Supabase expira o access em ~1h)."""
    sessao = get_identidade().renovar(dados.refreshToken)
    if sessao is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sessão expirada. Entre novamente.")
    return RefreshOut(token=sessao.token, refreshToken=sessao.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def sair(authorization: str | None = Header(default=None)):
    if authorization and authorization.lower().startswith("bearer "):
        get_identidade().encerrar(authorization.split(" ", 1)[1].strip())


@router.get("/me", response_model=UserOut)
def me(usuario: Usuario = Depends(usuario_livre), session: Session = Depends(get_session)):
    return para_userout(usuario, session)


@router.patch("/me", response_model=UserOut)
def atualizar_perfil(
    dados: PerfilPatch,
    usuario: Usuario = Depends(usuario_atual),
    session: Session = Depends(get_session),
):
    """Cada um edita os próprios dados de contato (nome, e-mail, telefone).
    Papel e cooperativa não mudam por aqui."""
    if dados.email is not None and (erro := erro_de_email(dados.email)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, erro)
    if dados.name is not None and dados.name.strip():
        usuario.name = dados.name.strip()
    if dados.email is not None:
        usuario.email = dados.email.strip()
    if dados.phone is not None:
        usuario.phone = dados.phone.strip() or None
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return para_userout(usuario, session)


@router.patch("/senha")
def trocar_senha(
    dados: TrocarSenhaIn,
    usuario: Usuario = Depends(usuario_livre),
    session: Session = Depends(get_session),
):
    identidade = get_identidade()
    if not identidade.conferir_senha(usuario, dados.senha_atual):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Senha atual incorreta")
    if dados.nova_senha == dados.senha_atual:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "A nova senha precisa ser diferente da atual")
    problema = erro_de_politica(dados.nova_senha)
    if problema:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, problema)

    identidade.definir_senha(usuario, dados.nova_senha)
    usuario.trocar_senha = False
    session.add(usuario)
    session.commit()
    return {"ok": True}
