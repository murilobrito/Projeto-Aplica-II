"""Gera coletas e correções recentes de demonstração nas cooperativas que já existem.

Os painéis olham os últimos 7, 30 e 90 dias, então dados antigos deixam de aparecer. Rode
quando precisar de movimento recente (por exemplo, antes de uma apresentação):

    python -m scripts.popular_demo                       # 45 dias, ~60 itens por dia por cooperativa
    python -m scripts.popular_demo --dias 90 --por-dia 40
    python -m scripts.popular_demo --remover             # apaga só o que este script gerou

Tudo o que é gerado leva model_version="demo", por isso --remover não toca nos seus dados reais.
"""

import argparse
import datetime as dt
import random
import sys

from sqlalchemy import delete
from sqlmodel import Session, select

from app import estatisticas as est
from app.database import engine, init_db
from app.materiais import MATERIAIS
from app.models import Coleta, Cooperativa, Correcao, Dispositivo, Usuario
from app.seed import PARES_CORRECAO, PESO_MIX

MARCA = "demo"
TAXA_DE_CORRECAO = 0.045

TITULOS = {
    "plastico": ["Garrafa PET 2L", "Embalagem de detergente", "Pote de margarina", "Tampa plástica"],
    "papel": ["Caixa de papelão", "Jornal", "Papel branco", "Revista"],
    "metal": ["Lata de alumínio", "Lata de conserva", "Tampa metálica"],
    "vidro": ["Garrafa long neck", "Pote de conserva", "Garrafa de vidro"],
    "organico": ["Casca de fruta", "Resto de comida"],
}


def remover(session: Session) -> None:
    session.exec(delete(Correcao).where(Correcao.model_version == MARCA))
    resultado = session.exec(delete(Coleta).where(Coleta.model_version == MARCA))
    session.commit()
    print(f"{resultado.rowcount} coletas de demonstração removidas (e as correções ligadas a elas).")


def gerar(session: Session, dias: int, por_dia: int, sorteio: random.Random) -> None:
    agora = dt.datetime.now(dt.timezone.utc)
    hoje = est.hoje()
    materiais = [m for m, peso in PESO_MIX for _ in range(peso)]

    for coop in session.exec(select(Cooperativa).where(Cooperativa.ativa)).all():
        catadores = session.exec(
            select(Usuario).where(Usuario.cooperativa_id == coop.id, Usuario.role == "catador", Usuario.active)
        ).all()
        if not catadores:
            print(f"{coop.razao}: sem catadores ativos, nada a gerar.")
            continue
        lixeira_de = {
            d.catador_id: d.id
            for d in session.exec(select(Dispositivo).where(Dispositivo.cooperativa_id == coop.id)).all()
            if d.catador_id
        }
        ritmo = [sorteio.uniform(0.7, 1.3) for _ in catadores]

        coletas: list[Coleta] = []
        for atras in range(dias - 1, -1, -1):
            dia = hoje - dt.timedelta(days=atras)
            fator = 0.35 if dia.weekday() >= 5 else 1.0
            for _ in range(round(por_dia * fator * sorteio.uniform(0.75, 1.25))):
                momento = dt.datetime.combine(dia, dt.time(sorteio.randint(7, 17), sorteio.randint(0, 59)), tzinfo=est.FUSO)
                if momento > agora:
                    continue
                catador = sorteio.choices(catadores, weights=ritmo)[0]
                material = sorteio.choice(materiais)
                coletas.append(
                    Coleta(
                        cooperativa_id=coop.id,
                        material=material,
                        title=sorteio.choice(TITULOS.get(material, [MATERIAIS[material]])),
                        confidence=sorteio.choice([3, 4, 4, 5, 5]),
                        catador_id=catador.login_id,
                        device_id=lixeira_de.get(catador.login_id),
                        model_version=MARCA,
                        created_at=momento,
                    )
                )
        session.add_all(coletas)
        session.flush()

        correcoes = 0
        for c in coletas:
            if sorteio.random() >= TAXA_DE_CORRECAO:
                continue
            detectado, corrigido = sorteio.choice(PARES_CORRECAO)
            session.add(
                Correcao(
                    cooperativa_id=coop.id,
                    coleta_id=c.id,
                    material_detectado=c.material,
                    material_corrigido=corrigido if corrigido != c.material else detectado,
                    confidence=sorteio.randint(78, 98),
                    catador_id=c.catador_id,
                    device_id=c.device_id,
                    model_version=MARCA,
                    created_at=min(c.created_at + dt.timedelta(minutes=sorteio.randint(1, 15)), agora),
                )
            )
            correcoes += 1
        session.commit()
        print(f"{coop.razao}: {len(coletas)} coletas e {correcoes} correções geradas.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dias", type=int, default=45, help="quantos dias para trás gerar (padrão 45)")
    parser.add_argument("--por-dia", type=int, default=60, help="itens por dia por cooperativa em dia útil (padrão 60)")
    parser.add_argument("--remover", action="store_true", help="apaga o que este script gerou antes")
    parser.add_argument("--semente", type=int, help="fixa o sorteio, para repetir o mesmo resultado")
    args = parser.parse_args()

    init_db()
    with Session(engine) as session:
        if args.remover:
            remover(session)
        else:
            gerar(session, args.dias, args.por_dia, random.Random(args.semente))
    return 0


if __name__ == "__main__":
    sys.exit(main())
