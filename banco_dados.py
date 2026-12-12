import sqlite3

from pathlib import Path


CAMINHO_BANCO = (
    Path(__file__).resolve().parent
    / "dados"
    / "escritorio.db"
)


def configurar_conexao(conexao):

    try:

        conexao.row_factory = sqlite3.Row

        conexao.execute(
            "PRAGMA foreign_keys = ON"
        )

        return conexao

    except Exception:

        conexao.close()

        raise



def conectar():

    from persistencia_protegida import (
        exigir_banco_protegido
    )

    from controle_inicializacao import (
        bloqueio_inicializacao_existe
    )

    if bloqueio_inicializacao_existe():

        raise PermissionError(
            "Operacao bloqueada pela seguranca."
        )

    conexao = conectar_banco_existente()

    try:

        exigir_banco_protegido(conexao)

        return conexao

    except BaseException:

        conexao.close()

        raise


def conectar_banco_existente():

    uri = (
        CAMINHO_BANCO.absolute().as_uri()
        + "?mode=rw"
    )

    conexao = sqlite3.connect(
        uri,
        uri=True
    )

    return configurar_conexao(conexao)


def _reservar_arquivo_banco():

    CAMINHO_BANCO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with CAMINHO_BANCO.open("xb"):

        pass

    return CAMINHO_BANCO


def main():

    conexao = conectar()

    try:

        print(
            "Banco de dados conectado "
            "com sucesso!"
        )

    finally:

        conexao.close()


if __name__ == "__main__":

    main()
