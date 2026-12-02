import datetime as dt
from typing import Literal

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app import estatisticas as est
from app.database import get_session
from app.deps import usuario_atual
from app.models import Coleta, Correcao, Usuario

router = APIRouter(prefix="/catador", tags=["catador"])

JANELAS = {"hoje": 1, "semana": 7, "mes": 30}


@router.get("/painel")
def painel(session: Session = Depends(get_session), atual: Usuario = Depends(usuario_atual)):
    """Os números de quem está logado: hoje, precisão, sequência de dias e a semana."""
    coletas = est.recentes(session, Coleta, None, 60, catador_id=atual.login_id)
    correcoes = est.recentes(session, Correcao, None, 30, catador_id=atual.login_id)
    itens_30d = len(est.na_janela(coletas, 30))

    por_dia = est.itens_por_dia(coletas, 60)  # do mais antigo até hoje
    recentes_primeiro = por_dia[::-1]
    # quem ainda não triou hoje não perde a sequência de ontem
    i = 0 if recentes_primeiro[0] else 1
    sequencia = 0
    while i < len(recentes_primeiro) and recentes_primeiro[i]:
        sequencia += 1
        i += 1

    hoje = est.hoje()
    semana = [
        {"day": est.DIAS_DA_SEMANA[(hoje - dt.timedelta(days=6 - k)).weekday()], "items": por_dia[-7 + k]}
        for k in range(7)
    ]
    return {
        "itemsToday": por_dia[-1],
        "itemsYesterday": por_dia[-2],
        "accuracy": est.precisao(itens_30d, len(est.na_janela(correcoes, 30))),
        "streakDays": sequencia,
        "week": semana,
    }


@router.get("/historico")
def historico(
    periodo: Literal["hoje", "semana", "mes"] = "hoje",
    session: Session = Depends(get_session),
    atual: Usuario = Depends(usuario_atual),
):
    dias = JANELAS[periodo]
    coletas = est.na_janela(est.recentes(session, Coleta, None, dias, catador_id=atual.login_id), dias)
    coletas.sort(key=lambda c: c.created_at, reverse=True)

    corrigidas = set(
        session.exec(
            select(Correcao.coleta_id).where(Correcao.catador_id == atual.login_id, Correcao.coleta_id.is_not(None))
        ).all()
    )
    return [
        {
            "id": c.id,
            "material": c.material,
            "item": c.title,
            "ago": est.quando(c.created_at),
            "status": "corrigido" if c.id in corrigidas else "validado",
        }
        for c in coletas[:200]
    ]
