
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing, contextmanager

from backup import (
    PASTA_BACKUPS,
    verificar_integridade
)


PASTA_RECUPERACAO = (
    Path(__file__).resolve().parent
    / "recuperacao"
)


TABELAS_OBRIGATORIAS = {
    "clientes",
    "contratos",
    "parcelas",
    "pagamentos",
    "cobrancas",
    "usuarios"
}


def listar_backups():

    return sorted(
        PASTA_BACKUPS.glob("escritorio_*.enc"),
        reverse=True
    )


def validar_tabelas(conexao):

    registros = conexao.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
    """).fetchall()

    tabelas = {
        registro[0]
        for registro in registros
    }

    faltantes = (
        TABELAS_OBRIGATORIAS - tabelas
    )

    if faltantes:

        raise RuntimeError(
            "Tabelas ausentes: "
            + ", ".join(sorted(faltantes))
        )

    return True


def validar_banco(conexao):

    if not verificar_integridade(conexao):

        raise RuntimeError(
            "Banco com falha de integridade."
        )

    validar_tabelas(conexao)

    violacoes = conexao.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if violacoes:

        raise RuntimeError(
            "Banco com referências inválidas."
        )



@contextmanager
def abrir_backup_protegido(arquivo):

    from proteger_backup import (
        recuperar_backup_protegido
    )

    from persistencia_protegida import (
        exigir_banco_protegido
    )

    arquivo = Path(arquivo).resolve()

    if not arquivo.is_file():
        raise FileNotFoundError(
            "Backup nao encontrado."
        )

    if arquivo.parent != PASTA_BACKUPS.resolve():
        raise ValueError(
            "Arquivo fora da pasta de backups."
        )

    if arquivo.suffix.lower() != ".enc":
        raise ValueError(
            "Backup sem protecao integral."
        )

    dados = recuperar_backup_protegido(arquivo)

    with closing(
        sqlite3.connect(":memory:")
    ) as conexao:

        conexao.deserialize(dados)

        conexao.row_factory = sqlite3.Row

        validar_banco(conexao)

        exigir_banco_protegido(conexao)

        conexao.execute("PRAGMA query_only = ON")

        yield conexao


def recuperar_em_memoria(arquivo):

    with abrir_backup_protegido(arquivo) as conexao:

        return {
            tabela: conexao.execute(
                f"SELECT COUNT(*) FROM {tabela}"
            ).fetchone()[0]
            for tabela in sorted(TABELAS_OBRIGATORIAS)
        }




def restaurar_backup(arquivo):

    return recuperar_em_memoria(arquivo)


def conferir_dados(arquivo):

    with closing(
        sqlite3.connect(
            arquivo.resolve().as_uri()
            + "?mode=ro",
            uri=True
        )
    ) as conexao:

        resumo = {}

        for tabela in sorted(TABELAS_OBRIGATORIAS):

            quantidade = conexao.execute(
                f"SELECT COUNT(*) FROM {tabela}"
            ).fetchone()[0]

            resumo[tabela] = quantidade

        return resumo


def main():

    backups = listar_backups()

    if not backups:

        print("Nenhum backup encontrado.")

        return

    print("\n=== BACKUPS DISPONÍVEIS ===")

    for numero, arquivo in enumerate(
        backups,
        start=1
    ):

        print(f"{numero} - {arquivo.name}")

    try:

        opcao = int(
            input("\nSelecione um backup: ")
        )

        if not 1 <= opcao <= len(backups):

            print("Opção inválida.")

            return

        escolhido = backups[opcao - 1]

        print(f"\nBackup escolhido: {escolhido.name}")

        confirmacao = input(
            "Digite RESTAURAR para confirmar: "
        )

        if confirmacao.strip().upper() != "RESTAURAR":

            print("Operação cancelada.")

            return

        resumo = recuperar_em_memoria(escolhido)

        print("\n=== BANCO RECUPERADO ===")

        print(f"Arquivo: {escolhido.name}")
        print("Recuperacao em memoria: OK")
        print("Criptografia: OK")

        print("Integridade: OK")

        print("\nRegistros recuperados:")

        for tabela, quantidade in resumo.items():

            print(f"{tabela}: {quantidade}")

        print("\nValidacao da recuperacao concluida!")
        print("Nenhuma copia desprotegida foi criada.")

        print("O banco principal não foi alterado.")

    except Exception as erro:

        print(f"Erro na recuperação: {erro}")

        raise SystemExit(1)


if __name__ == "__main__":

    main()
