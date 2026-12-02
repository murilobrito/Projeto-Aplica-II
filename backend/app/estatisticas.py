"""Números do painel, calculados a partir das coletas e correções gravadas no banco."""

import datetime as dt
from collections import defaultdict
from collections.abc import Iterable

from sqlmodel import Session, select

from app.models import Coleta

# O Brasil não tem horário de verão desde 2019: "hoje" é o dia no fuso de Brasília.
FUSO = dt.timezone(dt.timedelta(hours=-3))

# Não há balança no MVP. Cada item vale o peso médio do seu material, a menos que a
# coleta traga o peso medido (Coleta.peso_kg).
PESO_MEDIO_KG = {
    "plastico": 0.05,
    "papel": 0.2,
    "metal": 0.04,
    "vidro": 0.4,
    "organico": 0.3,
    "outros": 0.1,
}

DIAS_DA_SEMANA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def _utc(momento: dt.datetime) -> dt.datetime:
    return momento.replace(tzinfo=dt.timezone.utc) if momento.tzinfo is None else momento


def dia_local(momento: dt.datetime) -> dt.date:
    return _utc(momento).astimezone(FUSO).date()


def hoje() -> dt.date:
    return dt.datetime.now(FUSO).date()


def inicio_do_dia_utc(dia: dt.date) -> dt.datetime:
    """Meia-noite de `dia` em Brasília, em UTC."""
    return dt.datetime.combine(dia, dt.time.min, tzinfo=FUSO).astimezone(dt.timezone.utc)


def recentes(session: Session, modelo, coop: int | None, dias: int, **filtros) -> list:
    """Coletas ou correções dos últimos `dias` dias, da cooperativa `coop` (ou de todas, se nula)."""
    corte = inicio_do_dia_utc(hoje() - dt.timedelta(days=dias - 1))
    consulta = select(modelo).where(modelo.created_at >= corte)
    if coop is not None:
        consulta = consulta.where(modelo.cooperativa_id == coop)
    for campo, valor in filtros.items():
        consulta = consulta.where(getattr(modelo, campo) == valor)
    return list(session.exec(consulta).all())


def peso_kg(coleta: Coleta) -> float:
    if coleta.peso_kg is not None:
        return coleta.peso_kg
    return PESO_MEDIO_KG.get(coleta.material, PESO_MEDIO_KG["outros"])


def na_janela(registros: Iterable, dias: int, deslocamento: int = 0) -> list:
    """Registros dos últimos `dias` dias (hoje incluído). Com `deslocamento`, a janela
    anterior de mesmo tamanho: deslocamento=dias olha os `dias` dias antes dessa."""
    fim = hoje() - dt.timedelta(days=deslocamento)
    inicio = fim - dt.timedelta(days=dias - 1)
    return [r for r in registros if inicio <= dia_local(r.created_at) <= fim]


def kg_total(coletas: Iterable[Coleta]) -> float:
    return round(sum(peso_kg(c) for c in coletas), 1)


def mix_por_peso(coletas: Iterable[Coleta]) -> list[dict]:
    kg: dict[str, float] = defaultdict(float)
    for c in coletas:
        kg[c.material] += peso_kg(c)
    total = sum(kg.values())
    if not total:
        return []
    return [
        {"material": material, "percent": round(valor * 100 / total), "kg": round(valor, 2)}
        for material, valor in sorted(kg.items(), key=lambda par: -par[1])
    ]


def _por_dia(coletas: Iterable[Coleta], dias: int, valor) -> list[float]:
    soma: dict[dt.date, float] = defaultdict(float)
    for c in coletas:
        soma[dia_local(c.created_at)] += valor(c)
    base = hoje()
    return [soma[base - dt.timedelta(days=dias - 1 - i)] for i in range(dias)]


def kg_por_dia(coletas: Iterable[Coleta], dias: int) -> list[float]:
    return [round(v, 1) for v in _por_dia(coletas, dias, peso_kg)]


def itens_por_dia(coletas: Iterable[Coleta], dias: int) -> list[int]:
    return [int(v) for v in _por_dia(coletas, dias, lambda _: 1)]


def variacao(atual: float, anterior: float) -> str:
    if not anterior:
        return "—"
    pct = (atual - anterior) / anterior * 100
    if pct > 999:  # período anterior quase sem dados: o número exato não diz nada
        return ">+999%"
    return f"{pct:+.1f}%".replace(".", ",")


def precisao(itens: int, correcoes: int) -> float | None:
    """% de itens que não precisaram de correção; nulo quando ainda não há itens."""
    if not itens:
        return None
    return round(max(0.0, 100 - correcoes * 100 / itens), 1)


def idade_em_dias(momento: dt.datetime) -> int:
    return (hoje() - dia_local(momento)).days


def quando(momento: dt.datetime) -> str:
    minutos = int((dt.datetime.now(dt.timezone.utc) - _utc(momento)).total_seconds() // 60)
    if minutos < 1:
        return "Agora"
    if minutos < 60:
        return f"Há {minutos} min"
    dias = idade_em_dias(momento)
    if dias == 0:
        horas = minutos // 60
        return "Há 1 hora" if horas == 1 else f"Há {horas} horas"
    if dias == 1:
        return "Ontem"
    return f"Há {dias} dias"
