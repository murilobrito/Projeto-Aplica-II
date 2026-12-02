"""Cria no Supabase Auth a conta de cada usuário do banco que ainda não tem uma.

Rode uma vez, de dentro de backend/, com as variáveis SUPABASE_* e AUTH_PROVIDER=supabase
no .env (ou no ambiente):

    python -m scripts.migrar_para_supabase

Cada usuário recebe uma senha provisória aleatória, mostrada só aqui, e precisa trocá-la
no primeiro acesso (use --sem-troca para contas de demonstração). Quem já tem conta é
ignorado, então dá para rodar de novo sem duplicar nada.
"""

import argparse
import sys

from sqlmodel import Session, select

from app.config import settings
from app.database import engine, init_db
from app.identidade import get_identidade
from app.models import Usuario
from app.security import gerar_senha_provisoria


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sem-troca", action="store_true", help="não exige a troca da senha no primeiro acesso")
    args = parser.parse_args()

    if settings.auth_provider != "supabase":
        print("Defina AUTH_PROVIDER=supabase (e as chaves SUPABASE_*) antes de rodar.")
        return 1

    init_db()
    identidade = get_identidade()
    criados: list[tuple[str, str, str, str]] = []

    with Session(engine) as session:
        pendentes = session.exec(select(Usuario).where(Usuario.auth_id.is_(None)).order_by(Usuario.login_id)).all()
        for usuario in pendentes:
            senha = gerar_senha_provisoria()
            identidade.criar(usuario, senha)
            usuario.trocar_senha = not args.sem_troca
            session.add(usuario)
            session.commit()  # um por um: se algo falhar no meio, o que já foi criado fica registrado
            criados.append((usuario.login_id, usuario.name, usuario.role, senha))

    if not criados:
        print("Todos os usuários já têm conta no Supabase Auth.")
        return 0

    print(f"{len(criados)} conta(s) criada(s). Guarde as senhas agora, elas não são mostradas de novo:\n")
    print(f"{'ID':<9} {'Perfil':<12} {'Senha provisória':<18} Nome")
    for login_id, nome, perfil, senha in criados:
        print(f"{login_id:<9} {perfil:<12} {senha:<18} {nome}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
