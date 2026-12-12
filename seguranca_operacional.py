import sqlite3

import banco_dados

from contextlib import closing
from diagnostico_seguranca import diagnosticar_seguranca
from controle_inicializacao import bloqueio_inicializacao_existe
from inicializar_sistema import TABELAS_OBRIGATORIAS


from persistencia_protegida import (
    exigir_banco_protegido
)


def verificar_banco_operacional():
    caminho = banco_dados.CAMINHO_BANCO

    if not caminho.is_file():
        return False

    uri = caminho.absolute().as_uri() + "?mode=ro"

    with closing(sqlite3.connect(uri, uri=True)) as conexao:
        registros = conexao.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """
        ).fetchall()

        tabelas = {registro[0] for registro in registros}

        if not TABELAS_OBRIGATORIAS.issubset(tabelas):

            return False

        exigir_banco_protegido(conexao)

        return True

def consultar_seguranca_operacional():
    try:
        diagnostico = diagnosticar_seguranca()

        if diagnostico != "CHAVE_PROTEGIDA":
            return {
                "operacional": False,
                "motivo": diagnostico
            }

        if verificar_banco_operacional() is not True:
            return {
                "operacional": False,
                "motivo": "BANCO_INDISPONIVEL_OU_INCOMPLETO"
            }

        if bloqueio_inicializacao_existe() is not False:
            return {
                "operacional": False,
                "motivo": "INICIALIZACAO_BLOQUEADA"
            }

        return {
            "operacional": True,
            "motivo": "SISTEMA_OPERACIONAL"
        }

    except Exception:
        return {
            "operacional": False,
            "motivo": "FALHA_VERIFICACAO_SEGURANCA"
        }


def exigir_seguranca_operacional():
    resultado = consultar_seguranca_operacional()

    if resultado["operacional"] is not True:
        raise PermissionError(
            "Sistema indisponivel. "
            "Procure o administrador."
        )

    return True


def main():
    resultado = consultar_seguranca_operacional()

    print("=" * 50)
    print("SEGURANCA OPERACIONAL")
    print("=" * 50)

    print(
        "Sistema operacional:",
        "SIM" if resultado["operacional"] else "NAO"
    )

    print("Diagnostico:", resultado["motivo"])

    print("=" * 50)

    return 0 if resultado["operacional"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

    