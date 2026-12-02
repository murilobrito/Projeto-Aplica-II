"""Quem está do outro lado da API.

Em produção o Supabase Auth guarda as senhas e emite as sessões. Localmente, para
desenvolver sem internet, a própria API faz isso com bcrypt e JWT. As rotas só falam
com o que está aqui, então a troca de um para o outro não as afeta.
"""

import logging
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlsplit

import httpx
import jwt
from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.config import settings
from app.models import Usuario
from app.security import conferir_senha, criar_token, hash_senha, ler_token

log = logging.getLogger("ecotriagem.identidade")


@dataclass
class SessaoAuth:
    token: str
    refresh_token: str | None = None


class IdentidadeLocal:
    def entrar(self, usuario: Usuario, senha: str) -> SessaoAuth | None:
        if not conferir_senha(senha, usuario.senha_hash):
            return None
        return SessaoAuth(criar_token(usuario.login_id, usuario.role))

    def renovar(self, refresh_token: str) -> SessaoAuth | None:
        return None

    def usuario_do_token(self, token: str, session: Session) -> Usuario | None:
        try:
            sub = ler_token(token).get("sub")
        except jwt.PyJWTError:
            return None
        return session.get(Usuario, sub) if sub else None

    def criar(self, usuario: Usuario, senha: str) -> None:
        usuario.senha_hash = hash_senha(senha)

    def definir_senha(self, usuario: Usuario, senha: str) -> None:
        usuario.senha_hash = hash_senha(senha)

    def conferir_senha(self, usuario: Usuario, senha: str) -> bool:
        return conferir_senha(senha, usuario.senha_hash)

    def encerrar(self, token: str) -> None:
        pass


def _indisponivel() -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Serviço de autenticação indisponível. Tente de novo.")


class IdentidadeSupabase:
    def __init__(self) -> None:
        # o painel mostra a URL da API de dados (…/rest/v1/); só o endereço do projeto interessa
        partes = urlsplit(settings.supabase_url.strip())
        self.base = f"{partes.scheme}://{partes.netloc}/auth/v1"
        self._http = httpx.Client(timeout=10)
        # só responde chaves quando o projeto usa as chaves de assinatura assimétricas
        self._chaves = jwt.PyJWKClient(f"{self.base}/.well-known/jwks.json", lifespan=600, timeout=10)

    @staticmethod
    def email_de(login_id: str) -> str:
        return f"{login_id.lower()}@{settings.auth_email_domain}"

    def _chamar(self, metodo: str, caminho: str, chave: str, headers: dict | None = None, **kw) -> httpx.Response:
        cabecalhos = {"apikey": chave}
        if chave.startswith("eyJ"):  # chaves antigas (anon/service_role) são JWTs e vão também em Authorization
            cabecalhos["Authorization"] = f"Bearer {chave}"
        cabecalhos |= headers or {}
        try:
            return self._http.request(metodo, self.base + caminho, headers=cabecalhos, **kw)
        except httpx.HTTPError as exc:
            log.warning("Supabase Auth inacessível: %s", exc)
            raise _indisponivel() from exc

    def _sessao(self, r: httpx.Response) -> SessaoAuth | None:
        if r.status_code == 200:
            corpo = r.json()
            return SessaoAuth(corpo["access_token"], corpo.get("refresh_token"))
        if r.status_code == 429:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Muitas tentativas. Aguarde alguns minutos e tente de novo.")
        if r.status_code in (400, 422):
            return None  # senha errada, refresh vencido ou já usado
        # 401/403/5xx: não é culpa de quem digitou; provavelmente as chaves estão erradas
        log.error("Supabase Auth respondeu %s: %s", r.status_code, r.text[:200])
        raise _indisponivel()

    def entrar(self, usuario: Usuario, senha: str) -> SessaoAuth | None:
        r = self._chamar(
            "POST", "/token", settings.supabase_publishable_key,
            params={"grant_type": "password"},
            json={"email": self.email_de(usuario.login_id), "password": senha},
        )
        return self._sessao(r)

    def renovar(self, refresh_token: str) -> SessaoAuth | None:
        r = self._chamar(
            "POST", "/token", settings.supabase_publishable_key,
            params={"grant_type": "refresh_token"},
            json={"refresh_token": refresh_token},
        )
        return self._sessao(r)

    def _sub(self, token: str) -> str | None:
        try:
            alg = jwt.get_unverified_header(token).get("alg")
        except jwt.PyJWTError:
            return None

        if alg in ("ES256", "RS256"):
            try:
                chave = self._chaves.get_signing_key_from_jwt(token).key
                dados = jwt.decode(token, chave, algorithms=[alg], audience="authenticated", issuer=self.base)
            except jwt.PyJWKClientConnectionError as exc:
                log.warning("JWKS do Supabase inacessível: %s", exc)
                raise _indisponivel() from exc
            except jwt.PyJWTError:
                return None
            return dados.get("sub")

        if alg == "HS256":
            # projeto com a chave simétrica antiga: o próprio Supabase confirma o token
            r = self._chamar("GET", "/user", settings.supabase_publishable_key, headers={"Authorization": f"Bearer {token}"})
            if r.status_code == 200:
                return r.json().get("id")
            if r.status_code == 429 or r.status_code >= 500:
                raise _indisponivel()
        return None

    def usuario_do_token(self, token: str, session: Session) -> Usuario | None:
        sub = self._sub(token)
        if not sub:
            return None
        return session.exec(select(Usuario).where(Usuario.auth_id == sub)).first()

    def _falha_admin(self, r: httpx.Response) -> HTTPException:
        if r.status_code == 422 and "weak_password" in r.text:
            return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "A senha não atende à política de segurança do projeto")
        log.error("Supabase Auth (admin) respondeu %s: %s", r.status_code, r.text[:200])
        return HTTPException(status.HTTP_502_BAD_GATEWAY, "Não foi possível atualizar o acesso do usuário. Tente de novo.")

    def _localizar(self, email: str) -> str | None:
        pagina = 1
        while True:
            r = self._chamar("GET", "/admin/users", settings.supabase_secret_key, params={"page": pagina, "per_page": 200})
            if r.status_code != 200:
                raise self._falha_admin(r)
            usuarios = r.json().get("users", [])
            for u in usuarios:
                if (u.get("email") or "").lower() == email:
                    return u["id"]
            if len(usuarios) < 200:
                return None
            pagina += 1

    def criar(self, usuario: Usuario, senha: str) -> None:
        email = self.email_de(usuario.login_id)
        r = self._chamar(
            "POST", "/admin/users", settings.supabase_secret_key,
            json={
                "email": email,
                "password": senha,
                "email_confirm": True,
                "user_metadata": {"login_id": usuario.login_id, "name": usuario.name},
            },
        )
        if r.status_code in (200, 201):
            usuario.auth_id = r.json()["id"]
        elif r.status_code == 422 and "email_exists" in r.text:
            # sobra de um cadastro anterior que não chegou a gravar no banco: reaproveita
            existente = self._localizar(email)
            if existente is None:
                raise self._falha_admin(r)
            usuario.auth_id = existente
            self.definir_senha(usuario, senha)
        else:
            raise self._falha_admin(r)
        usuario.senha_hash = ""

    def definir_senha(self, usuario: Usuario, senha: str) -> None:
        if not usuario.auth_id:
            self.criar(usuario, senha)
            return
        r = self._chamar("PUT", f"/admin/users/{usuario.auth_id}", settings.supabase_secret_key, json={"password": senha})
        if r.status_code != 200:
            raise self._falha_admin(r)

    def conferir_senha(self, usuario: Usuario, senha: str) -> bool:
        return self.entrar(usuario, senha) is not None

    def encerrar(self, token: str) -> None:
        try:
            self._chamar(
                "POST", "/logout", settings.supabase_publishable_key,
                params={"scope": "local"}, headers={"Authorization": f"Bearer {token}"},
            )
        except HTTPException:
            pass  # sair nunca deve falhar para quem está saindo


@lru_cache
def get_identidade() -> IdentidadeLocal | IdentidadeSupabase:
    return IdentidadeSupabase() if settings.auth_provider == "supabase" else IdentidadeLocal()
