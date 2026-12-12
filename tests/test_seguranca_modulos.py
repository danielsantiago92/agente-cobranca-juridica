import unittest

from unittest.mock import Mock, patch

import agente
import automacao
import envio
import email_cobranca
import comunicacao_manual
import aprovacao
import cobrancas
import comunicacao


class TestSegurancaModulos(unittest.TestCase):

    def verificar_bloqueio(
        self, modulo, funcao, *args
    ):

        with patch.object(
            modulo,
            "exigir_seguranca_operacional",
            side_effect=PermissionError
        ) as seguranca:

            with self.assertRaises(PermissionError):
                funcao(*args)

            seguranca.assert_called_once()

    def test_agente_bloqueado(self):

        conexao = Mock()

        self.verificar_bloqueio(
            agente,
            agente.preparar_tarefas,
            conexao,
            []
        )

        self.assertEqual(conexao.mock_calls, [])

    def test_automacao_bloqueada(self):

        with patch.object(
            automacao,
            "exigir_seguranca_operacional",
            side_effect=PermissionError
        ), patch.object(
            automacao,
            "conectar"
        ) as conectar, patch.object(
            automacao,
            "executar_backup"
        ) as backup:

            self.assertFalse(
                automacao.executar_automacao()
            )

            conectar.assert_not_called()
            backup.assert_not_called()

    def test_envio_bloqueado(self):

        conexao = Mock()

        self.verificar_bloqueio(
            envio,
            envio.simular_envios,
            conexao
        )

        self.assertEqual(conexao.mock_calls, [])

    def test_email_bloqueado(self):

        conexao = Mock()

        self.verificar_bloqueio(
            email_cobranca,
            email_cobranca.preparar_email_cobranca,
            conexao,
            1,
            "Administrador"
        )

        self.assertEqual(conexao.mock_calls, [])

    def test_salvar_email_bloqueado(self):

        email = Mock()

        with patch.object(
            email_cobranca,
            "PASTA_EMAILS"
        ) as pasta:

            self.verificar_bloqueio(
                email_cobranca,
                email_cobranca.salvar_email,
                email,
                1
            )

            self.assertEqual(pasta.mock_calls, [])
            self.assertEqual(email.mock_calls, [])

    def test_comunicacao_manual_bloqueada(self):

        conexao = Mock()

        self.verificar_bloqueio(
            comunicacao_manual,
            comunicacao_manual.registrar_simulacao,
            conexao,
            1,
            "Administrador"
        )

        self.assertEqual(conexao.mock_calls, [])

    def test_aprovacao_bloqueada(self):

        conexao = Mock()

        self.verificar_bloqueio(
            aprovacao,
            aprovacao.aprovar_cobranca,
            conexao,
            1,
            "Administrador"
        )

        self.assertEqual(conexao.mock_calls, [])

    def test_cancelamento_bloqueado(self):

        conexao = Mock()

        self.verificar_bloqueio(
            aprovacao,
            aprovacao.cancelar_cobranca,
            conexao,
            1,
            "Teste",
            "Administrador"
        )

        self.assertEqual(conexao.mock_calls, [])

    def test_entradas_terminal_bloqueadas(self):

        modulos = (
            agente,
            envio,
            email_cobranca,
            comunicacao_manual,
            aprovacao,
            cobrancas,
            comunicacao
        )

        for modulo in modulos:

            with self.subTest(
                modulo=modulo.__name__
            ):

                with patch.object(
                    modulo,
                    "conectar"
                ) as conectar:

                    self.verificar_bloqueio(
                        modulo,
                        modulo.main
                    )

                    conectar.assert_not_called()

    def test_persistencia_bloqueada(self):

        conexao = Mock()

        self.verificar_bloqueio(
            cobrancas,
            cobrancas.salvar_tarefas,
            conexao,
            []
        )

        self.assertEqual(conexao.mock_calls, [])

    def test_preparacao_comunicacao_bloqueada(self):

        conexao = Mock()

        self.verificar_bloqueio(
            comunicacao,
            comunicacao.preparar_comunicacoes,
            conexao
        )

        self.assertEqual(conexao.mock_calls, [])


if __name__ == "__main__":
    unittest.main()