
from math import isfinite


PREFIXOS_PERIGOSOS = (
    "=",
    "+",
    "-",
    "@"
)


INDICADORES_PERMITIDOS = (
    "total_parcelas",
    "total_contratado",
    "total_recebido",
    "saldo_total",
    "saldo_vencido",
    "saldo_a_vencer",
    "saldo_vence_hoje",
    "pagamentos_pendentes"
)


def sanitizar_celula(valor):

    if not isinstance(valor, str):

        return valor

    texto = valor.lstrip()

    if texto.startswith(
        PREFIXOS_PERIGOSOS
    ):

        return "'" + valor

    return valor


def sanitizar_linha(linha):

    return [
        sanitizar_celula(valor)
        for valor in linha
    ]


def sanitizar_planilha(planilha):

    quantidade = 0

    for linha in planilha.iter_rows():

        for celula in linha:

            valor_original = celula.value

            valor_seguro = sanitizar_celula(
                valor_original
            )

            if valor_original != valor_seguro:

                celula.value = valor_seguro

                quantidade += 1

    return quantidade


def sanitizar_workbook(workbook):

    total = 0

    for planilha in workbook.worksheets:

        total += sanitizar_planilha(
            planilha
        )

    return total


def preparar_resumo_compartilhavel(resumo):

    if not isinstance(resumo, dict):

        raise ValueError(
            "Resumo financeiro inválido."
        )

    resultado = {}

    for campo in INDICADORES_PERMITIDOS:

        if campo not in resumo:

            raise ValueError(
                f"Indicador ausente: {campo}"
            )

        valor = resumo[campo]

        if type(valor) is not int:

            raise ValueError(
                f"Indicador inválido: {campo}"
            )

        if valor < 0:

            raise ValueError(
                f"Indicador negativo: {campo}"
            )

        resultado[campo] = valor

    return resultado


def main():

    print(
        "\n=== PROTECAO DE RELATORIOS ===\n"
    )

    exemplos = [
        "Cliente Teste",
        "=1+1",
        "+1+1",
        "-1+1",
        "@SUM(A1:A2)",
        "   =1+1",
        150000,
        -500,
        None
    ]

    for valor in exemplos:

        resultado = sanitizar_celula(
            valor
        )

        print(
            f"Original: {valor!r}"
            f" | Seguro: {resultado!r}"
        )

    print(
        "\n=== RESUMO COMPARTILHAVEL ===\n"
    )

    resumo = {
        "total_parcelas": 51,
        "total_contratado": 3770000,
        "total_recebido": 160000,
        "saldo_total": 3610000,
        "saldo_vencido": 750000,
        "saldo_a_vencer": 2600000,
        "saldo_vence_hoje": 260000,
        "pagamentos_pendentes": 70000,
        "nome": "Cliente Teste",
        "cpf": "123.456.789-00",
        "email": "teste@example.com"
    }

    resumo_seguro = (
        preparar_resumo_compartilhavel(
            resumo
        )
    )

    for campo, valor in resumo_seguro.items():

        print(f"{campo}: {valor}")

    print(
        "\nResumo preparado com sucesso."
    )


if __name__ == "__main__":

    main()

