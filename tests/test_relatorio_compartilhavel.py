
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import date

from openpyxl import load_workbook

from relatorio_compartilhavel import (
    gerar_relatorio_compartilhavel,
    INDICADORES
)

class TestRelatorioCompartilhavel(unittest.TestCase):

    def setUp(self):

        self.pasta = TemporaryDirectory()

        self.addCleanup(
            self.pasta.cleanup
        )

        self.resumo = {
            "total_parcelas": 51,
            "total_contratado": 3770000,
            "total_recebido": 160000,
            "saldo_total": 3610000,
            "saldo_vencido": 750000,
            "saldo_a_vencer": 2600000,
            "saldo_vence_hoje": 260000,
            "pagamentos_pendentes": 70000
        }

    def gerar_arquivo(self):

        with patch(
            "relatorio_compartilhavel.PASTA_RELATORIOS",
            Path(self.pasta.name)
        ), patch(
            "relatorio_compartilhavel.analisar_financeiro",
            return_value=[]
        ), patch(
            "relatorio_compartilhavel.gerar_resumo",
            return_value=self.resumo
        ):

            return gerar_relatorio_compartilhavel(
                None
            )

    def abrir_relatorio(self):

        arquivo = self.gerar_arquivo()

        wb = load_workbook(
            arquivo,
            data_only=False
        )

        self.addCleanup(wb.close)

        return wb

    def test_arquivo_criado(self):

        arquivo = self.gerar_arquivo()

        self.assertTrue(
            arquivo.is_file()
        )

    def test_extensao_arquivo(self):

        arquivo = self.gerar_arquivo()

        self.assertEqual(
            arquivo.suffix,
            ".xlsx"
        )

    def test_nome_arquivo(self):

        arquivo = self.gerar_arquivo()

        self.assertEqual(
            arquivo.name,
            f"relatorio_compartilhavel_{date.today()}.xlsx"
        )

    def test_quantidade_planilhas(self):

        wb = self.abrir_relatorio()

        self.assertEqual(
            len(wb.worksheets),
            1
        )

    def test_nome_planilha(self):

        wb = self.abrir_relatorio()

        self.assertEqual(
            wb.active.title,
            "Resumo Financeiro"
        )

    def test_cabecalho(self):

        wb = self.abrir_relatorio()

        aba = wb.active

        self.assertEqual(
            aba["A1"].value,
            "Indicador"
        )

        self.assertEqual(
            aba["B1"].value,
            "Valor"
        )

    def test_quantidade_indicadores(self):

        wb = self.abrir_relatorio()

        self.assertEqual(
            wb.active.max_row,
            9
        )

        self.assertEqual(
            wb.active.max_column,
            2
        )

    def test_indicadores_autorizados(self):

        wb = self.abrir_relatorio()

        indicadores = [
            linha[0]
            for linha in wb.active.iter_rows(
                min_row=2,
                values_only=True
            )
        ]

        self.assertEqual(
            indicadores,
            list(INDICADORES.values())
        )

    def test_total_parcelas(self):

        wb = self.abrir_relatorio()

        valor = wb.active["B2"].value

        self.assertEqual(valor, 51)

        self.assertIs(type(valor), int)

    def test_valores_financeiros(self):

        wb = self.abrir_relatorio()

        valores = dict(
            wb.active.iter_rows(
                min_row=2,
                values_only=True
            )
        )

        for chave, nome in INDICADORES.items():

            with self.subTest(indicador=chave):

                esperado = self.resumo[chave]

                if chave != "total_parcelas":

                    esperado /= 100

                self.assertEqual(
                    valores[nome],
                    esperado
                )

    def test_ausencia_dados_pessoais(self):

        dados_pessoais = {
            "nome": "Cliente Ficticio",
            "cpf": "123.456.789-00",
            "email": "teste@example.com",
            "telefone": "21999991234",
            "contrato": "CTR-999"
        }

        self.resumo.update(
            dados_pessoais
        )

        wb = self.abrir_relatorio()

        conteudo = " ".join(
            str(celula.value)
            for aba in wb.worksheets
            for linha in aba.iter_rows()
            for celula in linha
            if celula.value is not None
        )

        for valor in dados_pessoais.values():

            with self.subTest(valor=valor):

                self.assertNotIn(
                    valor,
                    conteudo
                )

    def test_ausencia_formulas(self):

        wb = self.abrir_relatorio()

        for aba in wb.worksheets:

            for linha in aba.iter_rows():

                for celula in linha:

                    self.assertNotEqual(
                        celula.data_type,
                        "f"
                    )

    def test_valores_numericos(self):

        wb = self.abrir_relatorio()

        for linha in wb.active.iter_rows(
            min_row=2,
            min_col=2,
            max_col=2
        ):

            self.assertEqual(
                linha[0].data_type,
                "n"
            )

    def test_indicador_ausente(self):

        del self.resumo["saldo_total"]

        with self.assertRaises(ValueError):

            self.gerar_arquivo()

    def test_indicador_invalido(self):

        self.resumo["saldo_total"] = "=1+1"

        with self.assertRaises(ValueError):

            self.gerar_arquivo()

    def test_nao_gerar_arquivo_invalido(self):

        self.resumo["saldo_total"] = -500

        with self.assertRaises(ValueError):

            self.gerar_arquivo()

        arquivos = list(
            Path(self.pasta.name).glob("*.xlsx")
        )

        self.assertEqual(
            arquivos,
            []
        )

if __name__ == "__main__":

    unittest.main()

    