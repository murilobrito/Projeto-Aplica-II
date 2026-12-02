import datetime as dt
from collections import defaultdict

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app import estatisticas as est
from app.database import get_session
from app.deps import coop_do_escopo, exige_papel
from app.models import Coleta, Correcao, Usuario

router = APIRouter(tags=["equipe"])


@router.get("/equipe/desempenho")
def desempenho_da_equipe(
    cooperativa_id: int | None = None,  # só vale para o admin
    session: Session = Depends(get_session),
    atual: Usuario = Depends(exige_papel("admin", "gerente", "coordenador")),
):
    """Desempenho de cada catador nos últimos 30 dias, por ID de usuário."""
    coop = coop_do_escopo(atual, cooperativa_id)
    consulta = select(Usuario).where(Usuario.role == "catador")
    if coop is not None:
        consulta = consulta.where(Usuario.cooperativa_id == coop)
    catadores = session.exec(consulta).all()

    coletas_de: dict[str, list[Coleta]] = defaultdict(list)
    for c in est.na_janela(est.recentes(session, Coleta, coop, 30), 30):
        if c.catador_id:
            coletas_de[c.catador_id].append(c)
    correcoes_de: dict[str, int] = defaultdict(int)
    for c in est.na_janela(est.recentes(session, Correcao, coop, 30), 30):
        if c.catador_id:
            correcoes_de[c.catador_id] += 1

    hoje = est.hoje()
    iniciais = [est.DIAS_DA_SEMANA[(hoje - dt.timedelta(days=6 - i)).weekday()][0] for i in range(7)]

    saida = {}
    for u in catadores:
        dele = coletas_de[u.login_id]
        saida[u.login_id] = {
            "kg": est.kg_total(dele),
            "items": len(dele),
            "accuracy": est.precisao(len(dele), correcoes_de[u.login_id]),
            "corrections": correcoes_de[u.login_id],
            "weekKg": est.kg_por_dia(dele, 7),
            "weekDays": iniciais,
            "mix": est.mix_por_peso(dele),
        }
    return saida
