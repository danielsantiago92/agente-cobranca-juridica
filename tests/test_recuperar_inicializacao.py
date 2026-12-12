import unittest

from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

from recuperar_inicializacao import (
    avaliar_recuperacao,
    main
)


class TestRecuperarInicializacao(unittest.TestCase):

    def setUp(self):

        self.diagnostico = (
            "POSSIVEL_INICIALIZACAO_INCOMPLETA"
        )

        patcher = patch(
            "recuperar_inicializacao.diagnosticar_seguranca"
        )

        self.mock_diagnostico = patcher.start()

        self.addCleanup(patcher.stop)

        self.mock_diagnostico.return_value = (
            self.diagnostico
        )

    def test_diagnostico_compativel(self):

        resultado = avaliar_recuperacao()

        self.assertEqual(
            resultado["diagnostico"],
            self.diagnostico
        )

    def test_nova_chave_bloqueada(self):

        resultado = avaliar_recuperacao()

        self.assertIs(
            resultado["nova_chave_autorizada"],
            False
        )

    def test_exclusao_registro_bloqueada(self):

        resultado = avaliar_recuperacao()

        self.assertIs(
            resultado["exclusao_registro_autorizada"],
            False
        )

    def test_revisao_humana_obrigatoria(self):

        resultado = avaliar_recuperacao()

        self.assertIs(
            resultado["revisao_humana_necessaria"],
            True
        )

    def test_status_recuperacao_bloqueada(self):

        resultado = avaliar_recuperacao()

        self.assertEqual(
            resultado["status"],
            "RECUPERACAO_BLOQUEADA"
        )

    def test_diagnosticos_incompativeis(self):

        estados = (
            "REGISTRO_INVALIDO",
            "REGISTRO_INACESSIVEL",
            "EVIDENCIAS_INCONSISTENTES",
            "PROTEGIDA_SEM_REGISTRO",
            "CHAVE_PROTEGIDA",
            "MIGRACAO_NECESSARIA",
            "DIAGNOSTICO_INDETERMINADO",
            "SEM_EVIDENCIAS_DE_INSTALACAO",
            "INSTALACAO_SEM_CHAVE"
        )

        for estado in estados:

            with self.subTest(estado=estado):

                self.mock_diagnostico.return_value = (
                    estado
                )

                with self.assertRaises(PermissionError):

                    avaliar_recuperacao()

    def test_diagnostico_desconhecido(self):

        self.mock_diagnostico.return_value = (
            "DESCONHECIDO"
        )

        with self.assertRaises(PermissionError):

            avaliar_recuperacao()

    def test_diagnostico_nulo(self):

        self.mock_diagnostico.return_value = None

        with self.assertRaises(PermissionError):

            avaliar_recuperacao()

    def test_falha_no_diagnostico(self):

        self.mock_diagnostico.side_effect = (
            RuntimeError("Falha simulada.")
        )

        with self.assertRaises(RuntimeError):

            avaliar_recuperacao()

    def test_diagnostico_consultado(self):

        avaliar_recuperacao()

        self.mock_diagnostico.assert_called_once_with()

    def test_main_retorna_bloqueio(self):

        saida = StringIO()

        with redirect_stdout(saida):

            resultado = main()

        self.assertEqual(resultado, 1)

    def test_main_exibe_orientacoes(self):

        saida = StringIO()

        with redirect_stdout(saida):

            main()

        texto = saida.getvalue()

        self.assertIn(
            "RECUPERACAO_BLOQUEADA",
            texto
        )

        self.assertIn(
            "Geracao de nova chave bloqueada.",
            texto
        )

        self.assertIn(
            "Revisao humana necessaria.",
            texto
        )

        self.assertIn(
            "Nenhum arquivo foi modificado.",
            texto
        )


if __name__ == "__main__":

    unittest.main()
    