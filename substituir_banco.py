
import sqlite3

from contextlib import closing

from banco_dados import CAMINHO_BANCO

import os
import hashlib

from pathlib import Path
from tempfile import TemporaryDirectory

from proteger_backup import recuperar_backup_protegido

from aplicar_migracao import (
    obter_pasta_migracao,
    verificar_arquivos_auxiliares
)

from persistencia_protegida import (
    consultar_versao_criptografia
)

from restaurar_backup import (
    PASTA_RECUPERACAO,
    validar_banco,
    conferir_dados
)


def selecionar_recuperado():

    from restaurar_backup import (
        listar_backups,
        recuperar_em_memoria
    )

    arquivos = listar_backups()

    if not arquivos:
        raise FileNotFoundError(
            "Nenhum backup protegido encontrado."
        )

    arquivo = arquivos[0]

    recuperar_em_memoria(arquivo)

    return arquivo


def validar_arquivo(arquivo):

    from restaurar_backup import abrir_backup_protegido
    from persistencia_protegida import exigir_banco_protegido

    arquivo = Path(arquivo).resolve()

    if not arquivo.is_file():
        raise FileNotFoundError(
            "Arquivo nao encontrado."
        )

    if arquivo.suffix.lower() == ".enc":

        with abrir_backup_protegido(arquivo):
            return True

    with closing(
        sqlite3.connect(
            arquivo.as_uri() + "?mode=ro",
            uri=True
        )
    ) as conexao:

        validar_banco(conexao)

        exigir_banco_protegido(conexao)

    return True


def simular_substituicao(arquivo):

    from restaurar_backup import recuperar_em_memoria

    arquivo = Path(arquivo).resolve()

    if arquivo == CAMINHO_BANCO.resolve():
        raise ValueError(
            "O backup nao pode ser o banco principal."
        )

    resumo = recuperar_em_memoria(arquivo)

    return {
        "origem": arquivo,
        "destino": CAMINHO_BANCO,
        "banco_principal_existe": CAMINHO_BANCO.is_file(),
        "tamanho_bytes": arquivo.stat().st_size,
        "registros": resumo,
        "integridade": True,
        "modo": "SIMULACAO"
    }


def simular_recuperacao_protegida(arquivo):

    arquivo = Path(arquivo).resolve()

    pasta = (
        obter_pasta_migracao()
        / "backup_legado"
    ).resolve()

    if arquivo.parent != pasta:

        raise ValueError(
            "Backup fora da pasta autorizada."
        )

    dados = recuperar_backup_protegido(arquivo)

    with closing(
        sqlite3.connect(":memory:")
    ) as conexao:

        conexao.deserialize(dados)

        validar_banco(conexao)

        versao = consultar_versao_criptografia(
            conexao
        )

        from restaurar_backup import (
            TABELAS_OBRIGATORIAS
        )

        resumo = {}

        for tabela in sorted(TABELAS_OBRIGATORIAS):

            resumo[tabela] = conexao.execute(
                f"SELECT COUNT(*) FROM {tabela}"
            ).fetchone()[0]

    return {
        "modo": "SIMULACAO",
        "integridade": True,
        "versao_criptografia": versao,
        "registros": resumo,
        "tamanho_bytes": len(dados)
    }
    

def main():

    print("\n=== SIMULAÇÃO DE SUBSTITUIÇÃO ===")

    try:

        arquivo = selecionar_recuperado()

        resultado = simular_substituicao(
            arquivo
        )

        print(
            f"\nOrigem: {resultado['origem'].name}"
        )

        print(
            f"Destino: {resultado['destino'].name}"
        )

        print(
            f"Modo: {resultado['modo']}"
        )

        print(
            "Banco principal existe:",
            resultado["banco_principal_existe"]
        )

        tamanho = (
            resultado["tamanho_bytes"] / 1024
        )

        print(f"Tamanho: {tamanho:.2f} KB")

        print("Integridade: OK")

        print("\nRegistros disponíveis:")

        for tabela, quantidade in (
            resultado["registros"].items()
        ):

            print(f"{tabela}: {quantidade}")

        print("\n=== RESULTADO ===")

        print("Simulação concluída com sucesso.")

        print("Nenhum arquivo foi substituído.")

        print("Banco principal preservado.")

    except Exception as erro:

        print(f"Erro na simulação: {erro}")

        raise SystemExit(1)


if __name__ == "__main__":

    main()

