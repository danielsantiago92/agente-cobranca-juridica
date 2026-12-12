
from pathlib import Path

from openpyxl import load_workbook

PASTA_RELATORIOS = (
    Path(__file__).resolve().parent
    / "relatorios"
)

def localizar_relatorio():

    arquivos = list(
        PASTA_RELATORIOS.glob(
            "relatorio_financeiro_*.xlsx"
        )
    )

    if not arquivos:

        raise FileNotFoundError(
            "Nenhum relatório encontrado."
        )

    return max(
        arquivos,
        key=lambda arquivo: arquivo.stat().st_mtime
    )

def validar_relatorio(arquivo):

    workbook = load_workbook(
        arquivo,
        data_only=False,
        read_only=True
    )

    resultado = {
        "planilhas": 0,
        "celulas": 0,
        "formulas": 0,
        "numeros": 0,
        "textos": 0
    }

    try:

        for planilha in workbook.worksheets:

            resultado["planilhas"] += 1

            for linha in planilha.iter_rows():

                for celula in linha:

                    if celula.value is None:

                        continue

                    resultado["celulas"] += 1

                    if celula.data_type == "f":

                        resultado["formulas"] += 1

                    elif celula.data_type == "n":

                        resultado["numeros"] += 1

                    elif celula.data_type == "s":

                        resultado["textos"] += 1

        return resultado

    finally:

        workbook.close()

def main():

    print(
        "\n=== VALIDACAO DO RELATORIO ===\n"
    )

    arquivo = localizar_relatorio()

    print(f"Arquivo: {arquivo.name}")

    resultado = validar_relatorio(
        arquivo
    )

    print(
        f"Planilhas: {resultado['planilhas']}"
    )

    print(
        f"Celulas preenchidas: "
        f"{resultado['celulas']}"
    )

    print(
        f"Celulas numericas: "
        f"{resultado['numeros']}"
    )

    print(
        f"Celulas de texto: "
        f"{resultado['textos']}"
    )

    print(
        f"Formulas encontradas: "
        f"{resultado['formulas']}"
    )

    if resultado["formulas"] > 0:

        print(
            "\nATENCAO: foram encontradas formulas."
        )

        raise SystemExit(1)

    print(
        "\nNenhuma formula encontrada."
    )

    print(
        "Validacao concluida com sucesso."
    )

if __name__ == "__main__":

    main()

    