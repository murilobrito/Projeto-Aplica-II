from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session
from app.deps import usuario_atual
from app.models import Cooperativa, Usuario
from app.schemas import LoginIn, LoginOut, PerfilPatch, TrocarSenhaIn, UserOut
from app.security import conferir_senha, criar_token, hash_senha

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
    )


@router.post("/login", response_model=LoginOut)
def login(dados: LoginIn, session: Session = Depends(get_session)):
    ident = dados.identifier.strip().lower()
    usuarios = session.exec(select(Usuario)).all()
    usuario = next(
        (u for u in usuarios if (u.email or "").lower() == ident or u.login_id.lower() == ident),
        None,
    )
    if usuario is None or not usuario.active or not conferir_senha(dados.password, usuario.senha_hash):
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
    token = criar_token(usuario.login_id, usuario.role)
    return LoginOut(user=para_userout(usuario, session), token=token)


@router.get("/me", response_model=UserOut)
def me(usuario: Usuario = Depends(usuario_atual), session: Session = Depends(get_session)):
    return para_userout(usuario, session)


@router.patch("/me", response_model=UserOut)
def atualizar_perfil(
    dados: PerfilPatch,
    usuario: Usuario = Depends(usuario_atual),
    session: Session = Depends(get_session),
):
    """Cada um edita os próprios dados de contato (nome, e-mail, telefone).
    Papel e cooperativa não mudam por aqui."""
    if dados.name is not None and dados.name.strip():
        usuario.name = dados.name.strip()
    if dados.email is not None:
        usuario.email = dados.email.strip() or None
    if dados.phone is not None:
        usuario.phone = dados.phone.strip() or None
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return para_userout(usuario, session)


@router.patch("/senha")
def trocar_senha(
    dados: TrocarSenhaIn,
    usuario: Usuario = Depends(usuario_atual),
    session: Session = Depends(get_session),
):
    if not conferir_senha(dados.senha_atual, usuario.senha_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Senha atual incorreta")
    if len(dados.nova_senha) < 6:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "A nova senha precisa ter ao menos 6 caracteres")
    usuario.senha_hash = hash_senha(dados.nova_senha)
    session.add(usuario)
    session.commit()
    return {"ok": True}
