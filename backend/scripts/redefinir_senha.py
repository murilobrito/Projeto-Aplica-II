"""Gera uma senha provisória nova para um usuário e a mostra uma única vez.

Serve para quem perdeu o acesso e não tem um gerente por perto para redefinir pelo site:

    python -m scripts.redefinir_senha RV-0001

Por padrão o usuário precisa trocar a senha no próximo acesso; use --sem-troca para deixá-la
como está (contas de demonstração).
"""

import argparse
import sys

from sqlmodel import Session

from app.database import engine, init_db
from app.identidade import get_identidade
from app.models import Usuario
from app.security import gerar_senha_provisoria


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("login_id", help="ID do usuário, por exemplo RV-0001")
    parser.add_argument("--sem-troca", action="store_true", help="não exige a troca da senha no próximo acesso")
    args = parser.parse_args()

    init_db()
    with Session(engine) as session:
        usuario = session.get(Usuario, args.login_id.strip().upper())
        if usuario is None:
            print(f"Não existe usuário com o ID {args.login_id}.")
            return 1
        senha = gerar_senha_provisoria()
        get_identidade().definir_senha(usuario, senha)
        usuario.trocar_senha = not args.sem_troca
        session.add(usuario)
        session.commit()
        print(f"{usuario.login_id} ({usuario.name}, {usuario.role}): senha provisória {senha}")
        if not usuario.active:
            print("Atenção: este usuário está inativo e não consegue entrar até ser reativado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
