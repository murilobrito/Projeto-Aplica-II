from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app import estatisticas as est
from app.database import get_session
from app.deps import coop_do_escopo, usuario_atual
from app.models import Categoria, Coleta, Correcao, PrecoBase, Usuario

router = APIRouter(tags=["dashboard"])

PERIODOS = (7, 30, 90)


def _brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "~").replace(".", ",").replace("~", ".")


def _kg_texto(valor: float) -> str:
    casas = 0 if valor >= 100 else 1
    return f"{valor:,.{casas}f}".replace(",", "~").replace(".", ",").replace("~", ".") + " kg"


def _valor_do_lote(coletas: list[Coleta], precos: dict[str, float]) -> float:
    return sum(est.peso_kg(c) * precos.get(c.material, 0) for c in coletas)


@router.get("/dashboard")
def dashboard(
    cooperativa_id: int | None = None,  # só vale para o admin
    session: Session = Depends(get_session),
    atual: Usuario = Depends(usuario_atual),
):
    coop = coop_do_escopo(atual, cooperativa_id)
    precos = {c.id: c.base_price for c in session.exec(select(Categoria)).all()}
    if coop is not None:
        # preço-base que a própria cooperativa definiu
        for p in session.exec(select(PrecoBase).where(PrecoBase.cooperativa_id == coop)).all():
            precos[p.categoria_id] = p.base_price

    coletas = est.recentes(session, Coleta, coop, max(PERIODOS))
    correcoes = est.recentes(session, Correcao, coop, 2 * 30)

    c30, c30_antes = est.na_janela(coletas, 30), est.na_janela(coletas, 30, 30)
    k30, k30_antes = est.na_janela(correcoes, 30), est.na_janela(correcoes, 30, 30)
    kg30, kg30_antes = est.kg_total(c30), est.kg_total(c30_antes)
    valor30, valor30_antes = _valor_do_lote(c30, precos), _valor_do_lote(c30_antes, precos)
    taxa = len(k30) * 100 / len(c30) if c30 else 0.0
    taxa_antes = len(k30_antes) * 100 / len(c30_antes) if c30_antes else None

    kpis = [
        {"id": "volume", "label": "VOLUME TOTAL COLETADO", "value": _kg_texto(kg30), "delta": est.variacao(kg30, kg30_antes)},
        {"id": "valor", "label": "VALOR ESTIMADO DO LOTE", "value": _brl(valor30), "delta": est.variacao(valor30, valor30_antes), "highlight": True},
        {"id": "itens", "label": "ITENS CLASSIFICADOS", "value": f"{len(c30):,}".replace(",", "."), "delta": est.variacao(len(c30), len(c30_antes))},
        {
            "id": "correcao",
            "label": "TAXA DE CORREÇÃO",
            "value": f"{taxa:.1f}%".replace(".", ","),
            "delta": "—" if taxa_antes is None else f"{taxa - taxa_antes:+.1f} pp".replace(".", ","),
        },
    ]

    por_periodo = {str(d): est.na_janela(coletas, d) for d in PERIODOS}
    return {
        "kpis": kpis,
        "mix": est.mix_por_peso(c30),
        "mixPorPeriodo": {d: est.mix_por_peso(lista) for d, lista in por_periodo.items()},
        "dailyKg": est.kg_por_dia(c30, 30),
        "totalKg": {d: est.kg_total(lista) for d, lista in por_periodo.items()},
        "itemsToday": len(est.na_janela(coletas, 1)),
    }
