import sqlite3

from collections import Counter
from contextlib import closing

from banco_dados import CAMINHO_BANCO

from substituir_banco import (
    selecionar_recuperado,
    validar_arquivo
)

TABELAS = (
    "clientes",
    "contratos",
    "parcelas",
    "pagamentos",
    "cobrancas",
    "usuarios",
    "auditoria",
    "tentativas_login"
)

def consultar_tabela(conexao, tabela):

    if tabela not in TABELAS:

        raise ValueError("Tabela não autorizada.")

    cursor = conexao.execute(
        f"SELECT * FROM {tabela}"
    )

    colunas = tuple(
        coluna[0]
        for coluna in cursor.description
    )

    registros = Counter(
        tuple(registro)
        for registro in cursor.fetchall()
    )

    return colunas, registros


def consultar_banco(arquivo):

    from restaurar_backup import (
        abrir_backup_protegido,
        validar_banco
    )

    from persistencia_protegida import (
        exigir_banco_protegido
    )

    arquivo = arquivo.resolve()

    if arquivo.suffix.lower() == ".enc":

        with abrir_backup_protegido(arquivo) as conexao:

            return {
                tabela: consultar_tabela(conexao, tabela)
                for tabela in TABELAS
            }

    with closing(
        sqlite3.connect(
            arquivo.as_uri() + "?mode=ro",
            uri=True
        )
    ) as conexao:

        conexao.execute("BEGIN")

        validar_banco(conexao)

        exigir_banco_protegido(conexao)

        return {
            tabela: consultar_tabela(conexao, tabela)
            for tabela in TABELAS
        }


def comparar_bancos(principal, recuperado):

    divergencias = []

    for tabela in TABELAS:

        colunas_principal, registros_principal = (
            principal[tabela]
        )

        colunas_recuperado, registros_recuperado = (
            recuperado[tabela]
        )

        estrutura_igual = (
            colunas_principal == colunas_recuperado
        )

        registros_iguais = (
            registros_principal == registros_recuperado
        )

        quantidade_principal = sum(
            registros_principal.values()
        )

        quantidade_recuperado = sum(
            registros_recuperado.values()
        )

        print(f"\nTabela: {tabela}")

        print(
            f"Principal: {quantidade_principal}"
        )

        print(
            f"Recuperado: {quantidade_recuperado}"
        )

        if estrutura_igual and registros_iguais:

            print("Resultado: OK")

        else:

            print("Resultado: DIVERGÊNCIA")

            divergencias.append(tabela)

    return divergencias

def main():

    print("\n=== VALIDAÇÃO DE SEGURANÇA ===")

    try:

        recuperado = selecionar_recuperado()

        validar_arquivo(CAMINHO_BANCO)

        validar_arquivo(recuperado)

        principal = consultar_banco(
            CAMINHO_BANCO
        )

        dados_recuperados = consultar_banco(
            recuperado
        )

        divergencias = comparar_bancos(
            principal,
            dados_recuperados
        )

        print("\n=== RESULTADO FINAL ===")

        print(
            f"Tabelas comparadas: {len(TABELAS)}"
        )

        print(
            f"Tabelas divergentes: {len(divergencias)}"
        )

        if divergencias:

            print("\nNecessária revisão humana.")

            for tabela in divergencias:

                print(f"- {tabela}")

            raise SystemExit(1)

        print("Registros financeiros: OK")

        print("Usuários e permissões: OK")

        print("Hashes das senhas: OK")

        print("Auditoria: OK")

        print("Tentativas de login: OK")

        print("\nValidação concluída com sucesso!")

        print("Nenhum banco foi alterado.")

    except Exception as erro:

        print(f"Erro na validação: {erro}")

        raise SystemExit(1)

if __name__ == "__main__":

    main()

    