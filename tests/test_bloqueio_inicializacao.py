import unittest

from unittest.mock import patch

from bloqueio_inicializacao import (
    verificar_inicializacao
)


class TestBloqueioInicializacao(unittest.TestCase):

    def setUp(self):

        diagnostico = patch(
            "bloqueio_inicializacao.consultar_estado_instalacao"
        )

        self.diagnostico = diagnostico.start()

        self.addCleanup(
            diagnostico.stop
        )

        self.diagnostico.return_value = (
            "SEM_EVIDENCIAS"
        )


    def test_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            verificar_inicializacao()


    def test_autorizacao_false(self):

        with self.assertRaises(PermissionError):

            verificar_inicializacao(
                inicializacao_autorizada=False
            )


    def test_autorizacao_none(self):

        with self.assertRaises(PermissionError):

            verificar_inicializacao(
                inicializacao_autorizada=None
            )


    def test_autorizacao_numerica(self):

        with self.assertRaises(PermissionError):

            verificar_inicializacao(
                inicializacao_autorizada=1
            )


    def test_autorizacao_textual(self):

        with self.assertRaises(PermissionError):

            verificar_inicializacao(
                inicializacao_autorizada="True"
            )


    def test_instalacao_existente(self):

        self.diagnostico.return_value = (
            "INSTALACAO_EXISTENTE"
        )

        with self.assertRaises(PermissionError):

            verificar_inicializacao(
                inicializacao_autorizada=True
            )


    def test_instalacao_indeterminada(self):

        self.diagnostico.return_value = (
            "INDETERMINADA"
        )

        with self.assertRaises(PermissionError):

            verificar_inicializacao(
                inicializacao_autorizada=True
            )


    def test_estado_desconhecido(self):

        self.diagnostico.return_value = (
            "ESTADO_INVALIDO"
        )

        with self.assertRaises(RuntimeError):

            verificar_inicializacao(
                inicializacao_autorizada=True
            )


    def test_estado_nulo(self):

        self.diagnostico.return_value = None

        with self.assertRaises(RuntimeError):

            verificar_inicializacao(
                inicializacao_autorizada=True
            )


    def test_falha_acesso(self):

        self.diagnostico.side_effect = (
            PermissionError("Acesso negado")
        )

        with self.assertRaises(RuntimeError):

            verificar_inicializacao(
                inicializacao_autorizada=True
            )


    def test_falha_diagnostico(self):

        self.diagnostico.side_effect = (
            OSError("Falha simulada")
        )

        with self.assertRaises(RuntimeError):

            verificar_inicializacao(
                inicializacao_autorizada=True
            )


    def test_erro_validacao(self):

        self.diagnostico.side_effect = (
            ValueError("Dados invalidos")
        )

        with self.assertRaises(RuntimeError):

            verificar_inicializacao(
                inicializacao_autorizada=True
            )


    def test_inicializacao_permitida(self):

        self.assertIs(
            verificar_inicializacao(
                inicializacao_autorizada=True
            ),
            True
        )


    def test_diagnostico_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            verificar_inicializacao()

        self.diagnostico.assert_not_called()


    def test_preservacao_causa_erro(self):

        erro_original = OSError(
            "Falha simulada"
        )

        self.diagnostico.side_effect = (
            erro_original
        )

        with self.assertRaises(RuntimeError) as erro:

            verificar_inicializacao(
                inicializacao_autorizada=True
            )

        self.assertIs(
            erro.exception.__cause__,
            erro_original
        )


    def test_consulta_unica_diagnostico(self):

        verificar_inicializacao(
            inicializacao_autorizada=True
        )

        self.diagnostico.assert_called_once_with()


if __name__ == "__main__":

    unittest.main()
