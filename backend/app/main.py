from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.routers import (
    auth,
    catador,
    categorias,
    classificar,
    cooperativa,
    correcoes,
    dashboard,
    dispositivos,
    equipe,
    usuarios,
)
from app.seed import seed
from app.storage import PASTA_UPLOADS


@asynccontextmanager
async def lifespan(app: FastAPI):
    # No Vercel o banco do Supabase já está criado e populado; repetir isso a cada
    # partida a frio só atrasaria a primeira resposta.
    if not settings.serverless:
        init_db()
        seed()
    yield


app = FastAPI(title="EcoTriagem API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_origin_regex=settings.allowed_origin_regex,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Em produção as fotos ficam numa pasta temporária que ninguém consome por URL.
if not settings.serverless:
    app.mount("/uploads", StaticFiles(directory=PASTA_UPLOADS), name="uploads")

for modulo in (auth, catador, categorias, classificar, cooperativa, correcoes, dashboard, dispositivos, equipe, usuarios):
    app.include_router(modulo.router)


@app.get("/", tags=["status"])
def raiz():
    return {
        "servico": "EcoTriagem API",
        "docs": "/docs",
        "inferencia": settings.inference_mode,
        "autenticacao": settings.auth_provider,
    }
