
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from banco_dados import conectar
from financeiro import analisar_financeiro, gerar_resumo
from conformidade import analisar_conformidade
from cobrancas import consultar_cobrancas
from relatorios_seguros import sanitizar_workbook


PASTA_RELATORIOS = (
    Path(__file__).resolve().parent / "relatorios"
)

FORMATO_MOEDA = '"R$" #,##0.00'


def formatar_planilha(aba):

    for celula in aba[1]:

        celula.font = Font(
            bold=True,
            color="FFFFFF"
        )

        celula.fill = PatternFill(
            "solid",
            fgColor="17365D"
        )

        celula.alignment = Alignment(
            horizontal="center"
        )

    aba.freeze_panes = "A2"

    aba.auto_filter.ref = aba.dimensions

    for coluna in aba.columns:

        largura = max(
            len(str(celula.value or ""))
            for celula in coluna
        )

        letra = get_column_letter(
            coluna[0].column
        )

        aba.column_dimensions[letra].width = (
            min(largura + 4, 60)
        )


def formatar_moeda_colunas(aba, colunas):

    for coluna in colunas:

        for linha in range(2, aba.max_row + 1):

            aba.cell(
                row=linha,
                column=coluna
            ).number_format = FORMATO_MOEDA


def criar_resumo(wb, resumo):

    aba = wb.active
    aba.title = "Resumo"

    aba.append(["Indicador", "Valor"])

    indicadores = {
        "Total contratado": "total_contratado",
        "Total recebido": "total_recebido",
        "Saldo total": "saldo_total",
        "Saldo vencido": "saldo_vencido",
        "Saldo a vencer": "saldo_a_vencer",
        "Vence hoje": "saldo_vence_hoje",
        "Pagamentos pendentes": "pagamentos_pendentes"
    }

    for nome, chave in indicadores.items():

        aba.append([
            nome,
            resumo[chave] / 100
        ])

    formatar_moeda_colunas(aba, [2])
    formatar_planilha(aba)


def criar_inadimplentes(wb, parcelas):

    aba = wb.create_sheet("Inadimplentes")

    aba.append([
        "Cliente",
        "Contrato",
        "Saldo vencido",
        "Dias de atraso",
        "Status",
        "Elegível para cobrança"
    ])

    vencidas = sorted(
        parcelas,
        key=lambda p: p["saldo_centavos"],
        reverse=True
    )

    for p in vencidas:

        if p["dias_atraso"] <= 0:
            continue

        if p["saldo_centavos"] <= 0:
            continue

        aba.append([
            p["nome"],
            p["numero_contrato"],
            p["saldo_centavos"] / 100,
            p["dias_atraso"],
            p["status_financeiro"],
            "SIM" if p["cobranca_permitida"] else "NÃO"
        ])

    formatar_moeda_colunas(aba, [3])
    formatar_planilha(aba)


def criar_parcelas(wb, parcelas):

    aba = wb.create_sheet("Parcelas")

    aba.append([
        "Cliente",
        "Contrato",
        "Tipo",
        "Parcela",
        "Vencimento",
        "Valor contratado",
        "Valor pago",
        "Saldo",
        "Status"
    ])

    for p in parcelas:

        aba.append([
            p["nome"],
            p["numero_contrato"],
            p["tipo_honorario"],
            p["numero_parcela"],
            date.fromisoformat(p["data_vencimento"]),
            p["valor_centavos"] / 100,
            p["valor_pago"] / 100,
            p["saldo_centavos"] / 100,
            p["status_financeiro"]
        ])

        aba.cell(
            row=aba.max_row,
            column=5
        ).number_format = "DD/MM/YYYY"

    formatar_moeda_colunas(aba, [6, 7, 8])
    formatar_planilha(aba)


def criar_bloqueios(wb, parcelas):

    aba = wb.create_sheet("Bloqueios")

    aba.append([
        "Cliente",
        "Contrato",
        "Saldo vencido",
        "Motivo do bloqueio"
    ])

    for p in parcelas:

        if p["dias_atraso"] <= 0:
            continue

        if p["saldo_centavos"] <= 0:
            continue

        if p["cobranca_permitida"]:
            continue

        aba.append([
            p["nome"],
            p["numero_contrato"],
            p["saldo_centavos"] / 100,
            p["motivo_conformidade"]
        ])

    formatar_moeda_colunas(aba, [3])
    formatar_planilha(aba)


def criar_cobrancas(wb, cobrancas):

    aba = wb.create_sheet("Cobranças")

    aba.append([
        "ID",
        "Cliente",
        "Contrato",
        "Canal",
        "Saldo registrado",
        "Status"
    ])

    for c in cobrancas:

        aba.append([
            c["id_cobranca"],
            c["nome"],
            c["numero_contrato"],
            c["canal"],
            c["saldo_centavos"] / 100,
            c["status"]
        ])

    formatar_moeda_colunas(aba, [5])
    formatar_planilha(aba)



def gerar_relatorio(conexao):

    parcelas = analisar_financeiro(conexao)

    resumo = gerar_resumo(parcelas)

    parcelas = analisar_conformidade(parcelas)

    cobrancas = consultar_cobrancas(conexao)

    wb = Workbook()

    criar_resumo(wb, resumo)
    criar_inadimplentes(wb, parcelas)
    criar_parcelas(wb, parcelas)
    criar_bloqueios(wb, parcelas)
    criar_cobrancas(wb, cobrancas)

    PASTA_RELATORIOS.mkdir(exist_ok=True)

    arquivo = PASTA_RELATORIOS / (
        f"relatorio_financeiro_{date.today()}.xlsx"
    )

    sanitizar_workbook(wb)

    wb.save(arquivo)

    return arquivo



def main():

    conexao = conectar()

    try:

        arquivo = gerar_relatorio(conexao)

        print("\n=== RELATORIO GERENCIAL ===\n")

        print("Relatório gerado com sucesso!")

        print("Arquivo:", arquivo)

    finally:

        conexao.close()


if __name__ == "__main__":
    main()
