
from datetime import date

from openpyxl import Workbook

from banco_dados import conectar

from financeiro import (
    analisar_financeiro,
    gerar_resumo
)

from relatorio import (
    PASTA_RELATORIOS,
    FORMATO_MOEDA,
    formatar_planilha
)

from relatorios_seguros import (
    preparar_resumo_compartilhavel,
    sanitizar_workbook
)

INDICADORES = {
    "total_parcelas": "Total de parcelas",
    "total_contratado": "Total contratado",
    "total_recebido": "Total recebido",
    "saldo_total": "Saldo total",
    "saldo_vencido": "Saldo vencido",
    "saldo_a_vencer": "Saldo a vencer",
    "saldo_vence_hoje": "Vence hoje",
    "pagamentos_pendentes": "Pagamentos pendentes"
}

def gerar_relatorio_compartilhavel(conexao):

    parcelas = analisar_financeiro(conexao)

    resumo = gerar_resumo(parcelas)

    resumo_seguro = (
        preparar_resumo_compartilhavel(
            resumo
        )
    )

    wb = Workbook()

    aba = wb.active

    aba.title = "Resumo Financeiro"

    aba.append([
        "Indicador",
        "Valor"
    ])

    for chave, nome in INDICADORES.items():

        valor = resumo_seguro[chave]

        if chave == "total_parcelas":

            aba.append([
                nome,
                valor
            ])

        else:

            aba.append([
                nome,
                valor / 100
            ])

            aba.cell(
                row=aba.max_row,
                column=2
            ).number_format = FORMATO_MOEDA

    formatar_planilha(aba)

    sanitizar_workbook(wb)

    PASTA_RELATORIOS.mkdir(
        exist_ok=True
    )

    arquivo = PASTA_RELATORIOS / (
        f"relatorio_compartilhavel_"
        f"{date.today()}.xlsx"
    )

    try:

        wb.save(arquivo)

    finally:

        wb.close()

    return arquivo

def main():

    conexao = conectar()

    try:

        arquivo = (
            gerar_relatorio_compartilhavel(
                conexao
            )
        )

        print(
            "\n=== RELATORIO COMPARTILHAVEL ===\n"
        )

        print(
            "Relatorio gerado com sucesso."
        )

        print(
            f"Arquivo: {arquivo.name}"
        )

        print(
            "Somente indicadores agregados."
        )

        print(
            "Nenhum dado individual de cliente."
        )

    finally:

        conexao.close()

if __name__ == "__main__":

    main()

