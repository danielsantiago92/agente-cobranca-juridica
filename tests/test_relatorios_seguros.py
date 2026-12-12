
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date

from openpyxl import Workbook, load_workbook

from relatorios_seguros import (
    INDICADORES_PERMITIDOS,
    sanitizar_celula,
    sanitizar_linha,
    sanitizar_planilha,
    sanitizar_workbook,
    preparar_resumo_compartilhavel
)


class TestRelatoriosSeguros(unittest.TestCase):

    def setUp(self):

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


    def test_texto_normal(self):

        self.assertEqual(
            sanitizar_celula("Cliente Teste"),
            "Cliente Teste"
        )


    def test_prefixo_igual(self):

        self.assertEqual(
            sanitizar_celula("=1+1"),
            "'=1+1"
        )


    def test_prefixo_mais(self):

        self.assertEqual(
            sanitizar_celula("+1+1"),
            "'+1+1"
        )


    def test_prefixo_menos(self):

        self.assertEqual(
            sanitizar_celula("-1+1"),
            "'-1+1"
        )


    def test_prefixo_arroba(self):

        self.assertEqual(
            sanitizar_celula("@SUM(A1:A2)"),
            "'@SUM(A1:A2)"
        )


    def test_espacos_antes_formula(self):

        self.assertEqual(
            sanitizar_celula("   =1+1"),
            "'   =1+1"
        )


    def test_preservar_inteiro(self):

        resultado = sanitizar_celula(150000)

        self.assertEqual(resultado, 150000)

        self.assertIs(type(resultado), int)


    def test_preservar_negativo(self):

        self.assertEqual(
            sanitizar_celula(-500),
            -500
        )


    def test_preservar_decimal(self):

        resultado = sanitizar_celula(1500.50)

        self.assertEqual(resultado, 1500.50)

        self.assertIs(type(resultado), float)


    def test_preservar_nulo(self):

        self.assertIsNone(
            sanitizar_celula(None)
        )


    def test_preservar_data(self):

        data = date(2026, 12, 1)

        self.assertEqual(
            sanitizar_celula(data),
            data
        )


    def test_texto_vazio(self):

        self.assertEqual(
            sanitizar_celula(""),
            ""
        )


    def test_sanitizar_linha(self):

        linha = [
            "Cliente Teste",
            "=1+1",
            150000,
            None
        ]

        self.assertEqual(
            sanitizar_linha(linha),
            [
                "Cliente Teste",
                "'=1+1",
                150000,
                None
            ]
        )


    def test_sanitizacao_repetida(self):

        valor = sanitizar_celula("=1+1")

        self.assertEqual(
            sanitizar_celula(valor),
            valor
        )


    def test_sanitizar_planilha(self):

        workbook = Workbook()

        planilha = workbook.active

        planilha.append([
            "Cliente",
            "Saldo",
            "Observacao"
        ])

        planilha.append([
            "Cliente Teste",
            1500,
            "=1+1"
        ])

        quantidade = sanitizar_planilha(
            planilha
        )

        self.assertEqual(quantidade, 1)

        self.assertEqual(
            planilha["C2"].value,
            "'=1+1"
        )

        self.assertEqual(
            planilha["C2"].data_type,
            "s"
        )

        self.assertEqual(
            planilha["B2"].value,
            1500
        )

        workbook.close()


    def test_sanitizar_workbook(self):

        workbook = Workbook()

        primeira = workbook.active

        segunda = workbook.create_sheet(
            "Contratos"
        )

        primeira["A1"] = "=1+1"

        segunda["A1"] = "+1+1"

        quantidade = sanitizar_workbook(
            workbook
        )

        self.assertEqual(quantidade, 2)

        self.assertEqual(
            primeira["A1"].value,
            "'=1+1"
        )

        self.assertEqual(
            segunda["A1"].value,
            "'+1+1"
        )

        workbook.close()


    def test_gravar_excel_seguro(self):

        with TemporaryDirectory() as pasta:

            arquivo = (
                Path(pasta) / "teste.xlsx"
            )

            workbook = Workbook()

            planilha = workbook.active

            planilha["A1"] = "=1+1"

            planilha["B1"] = 1500

            sanitizar_workbook(workbook)

            workbook.save(arquivo)

            workbook.close()

            recuperado = load_workbook(
                arquivo,
                data_only=False
            )

            try:

                planilha = recuperado.active

                self.assertEqual(
                    planilha["A1"].data_type,
                    "s"
                )

                self.assertEqual(
                    planilha["A1"].value,
                    "'=1+1"
                )

                self.assertEqual(
                    planilha["B1"].data_type,
                    "n"
                )

                self.assertEqual(
                    planilha["B1"].value,
                    1500
                )

            finally:

                recuperado.close()


    def test_resumo_valido(self):

        resultado = (
            preparar_resumo_compartilhavel(
                self.resumo
            )
        )

        self.assertEqual(
            resultado,
            self.resumo
        )


    def test_remover_dados_pessoais(self):

        self.resumo.update({
            "nome": "Cliente Teste",
            "cpf": "123.456.789-00",
            "email": "teste@example.com",
            "telefone": "21999991234",
            "contrato": "CTR-001"
        })

        resultado = (
            preparar_resumo_compartilhavel(
                self.resumo
            )
        )

        self.assertEqual(
            set(resultado),
            set(INDICADORES_PERMITIDOS)
        )


    def test_indicador_ausente(self):

        del self.resumo["saldo_total"]

        with self.assertRaises(ValueError):

            preparar_resumo_compartilhavel(
                self.resumo
            )


    def test_indicador_negativo(self):

        self.resumo["saldo_total"] = -500

        with self.assertRaises(ValueError):

            preparar_resumo_compartilhavel(
                self.resumo
            )


    def test_tipos_invalidos(self):

        for valor in (
            "1500",
            1500.50,
            True,
            None,
            [],
            {}
        ):

            with self.subTest(valor=valor):

                self.resumo["saldo_total"] = valor

                with self.assertRaises(ValueError):

                    preparar_resumo_compartilhavel(
                        self.resumo
                    )


    def test_resumo_invalido(self):

        for resumo in (None, [], "resumo", 100):

            with self.subTest(resumo=resumo):

                with self.assertRaises(ValueError):

                    preparar_resumo_compartilhavel(
                        resumo
                    )


    def test_preservar_resumo_original(self):

        self.resumo["nome"] = "Cliente Teste"

        original = self.resumo.copy()

        preparar_resumo_compartilhavel(
            self.resumo
        )

        self.assertEqual(
            self.resumo,
            original
        )


if __name__ == "__main__":

    unittest.main()
