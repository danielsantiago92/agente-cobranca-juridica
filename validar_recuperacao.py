import sqlite3

from contextlib import closing

from banco_dados import CAMINHO_BANCO

from financeiro import (
    analisar_financeiro,
    gerar_resumo,
    formatar_moeda
)

from restaurar_backup import (
    PASTA_RECUPERACAO,
    validar_banco
)



def consultar_resumo(arquivo):

    from restaurar_backup import abrir_backup_protegido
    from persistencia_protegida import exigir_banco_protegido

    arquivo = arquivo.resolve()

    if arquivo.suffix.lower() == ".enc":

        with abrir_backup_protegido(arquivo) as conexao:

            return gerar_resumo(
                analisar_financeiro(conexao)
            )

    with closing(
        sqlite3.connect(
            arquivo.as_uri() + "?mode=ro",
            uri=True
        )
    ) as conexao:

        conexao.row_factory = sqlite3.Row

        conexao.execute("BEGIN")

        validar_banco(conexao)

        exigir_banco_protegido(conexao)

        return gerar_resumo(
            analisar_financeiro(conexao)
        )


def comparar_resumos(principal, recuperado):

    divergencias = []

    campos = sorted(
        set(principal) | set(recuperado)
    )

    for campo in campos:

        valor_principal = principal.get(campo)

        valor_recuperado = recuperado.get(campo)

        if valor_principal != valor_recuperado:

            divergencias.append({
                "campo": campo,
                "principal": valor_principal,
                "recuperado": valor_recuperado
            })

    return divergencias


def formatar_valor(campo, valor):

    if valor is None:

        return "Não encontrado"

    if campo == "total_parcelas":

        return str(valor)

    return formatar_moeda(valor)


def main():

    from substituir_banco import selecionar_recuperado

    arquivo = selecionar_recuperado()

    print("\n=== VALIDAÇÃO DA RECUPERAÇÃO ===")

    print(f"Banco principal: {CAMINHO_BANCO.name}")

    print(f"Banco recuperado: {arquivo.name}")

    principal = consultar_resumo(CAMINHO_BANCO)

    recuperado = consultar_resumo(arquivo)

    divergencias = comparar_resumos(
        principal,
        recuperado
    )

    print("\n=== COMPARAÇÃO FINANCEIRA ===")

    for campo in principal:

        valor_principal = principal[campo]

        valor_recuperado = recuperado.get(campo)

        print(f"\n{campo.upper()}")

        print(
            "Principal:",
            formatar_valor(campo, valor_principal)
        )

        print(
            "Recuperado:",
            formatar_valor(campo, valor_recuperado)
        )

        if valor_principal == valor_recuperado:

            print("Resultado: OK")

        else:

            print("Resultado: DIVERGÊNCIA")

    print("\n=== RESULTADO FINAL ===")

    print(f"Campos comparados: {len(set(principal) | set(recuperado))}")

    print(f"Divergências: {len(divergencias)}")

    if not divergencias:

        print("Validação financeira aprovada!")

    else:

        print("Foram encontradas divergências.")

        print("Necessária revisão humana.")

    print("Nenhum banco de dados foi alterado.")

    if divergencias:

        raise SystemExit(1)


if __name__ == "__main__":

    main()

