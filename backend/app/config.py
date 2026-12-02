import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./ecotriagem.db"

    # Em ambiente serverless (Vercel) o disco é só de leitura, o banco já está pronto
    # e cada requisição vive pouco; a variável SERVERLESS=1 força esse modo se o
    # Vercel não expuser a variável VERCEL.
    serverless: bool = bool(os.getenv("VERCEL"))

    # "local": senha e token JWT próprios, para desenvolver sem internet.
    # "supabase": o Supabase Auth cuida de senhas e sessões (obrigatório em produção).
    auth_provider: str = "local"
    jwt_secret: str = "troque-este-segredo"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    supabase_url: str = ""
    supabase_publishable_key: str = ""  # aceita também a chave "anon" antiga
    supabase_secret_key: str = ""  # aceita também a "service_role" antiga; só no servidor
    # O Supabase exige e-mail; o acesso por ID de usuário vira RV-1024@<este domínio>.
    # Nenhum e-mail é enviado para esse endereço.
    auth_email_domain: str = "login.ecotriall.app"

    max_upload_bytes: int = 5 * 1024 * 1024

    # "mock" = predições falsas (independe do modelo); "http" = serviço real.
    inference_mode: str = "mock"
    inference_url: str = "http://localhost:8001"

    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    allowed_origin_regex: str | None = None  # ex.: https://.*\.vercel\.app
    seed_password: str = "123456"

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


def _conferir(cfg: Settings) -> None:
    if cfg.auth_provider not in ("local", "supabase"):
        raise RuntimeError("AUTH_PROVIDER deve ser 'local' ou 'supabase'")
    if cfg.serverless and cfg.auth_provider != "supabase":
        raise RuntimeError(
            "Em produção o login precisa passar pelo Supabase Auth: defina AUTH_PROVIDER=supabase."
        )
    if cfg.auth_provider == "supabase":
        faltando = [
            nome
            for nome, valor in (
                ("SUPABASE_URL", cfg.supabase_url),
                ("SUPABASE_PUBLISHABLE_KEY", cfg.supabase_publishable_key),
                ("SUPABASE_SECRET_KEY", cfg.supabase_secret_key),
            )
            if not valor
        ]
        if faltando:
            raise RuntimeError("Com AUTH_PROVIDER=supabase faltam: " + ", ".join(faltando))
        if not cfg.supabase_url.strip().startswith(("https://", "http://")):
            raise RuntimeError("SUPABASE_URL deve começar com https://, por exemplo https://<ref>.supabase.co")


settings = Settings()
_conferir(settings)
