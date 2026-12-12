
import sqlite3
import unittest

from datetime import datetime, timedelta, timezone

from tentativas_login import (
    criar_tabela_tentativas,
    verificar_bloqueio,
    registrar_falha,
    limpar_tentativas,
    LIMITE_TENTATIVAS
)


class TestTentativasLogin(unittest.TestCase):

    def setUp(self):

        self.conexao = sqlite3.connect(":memory:")

        self.conexao.row_factory = sqlite3.Row

        criar_tabela_tentativas(self.conexao)

        self.usuario = "financeiro"


    def tearDown(self):

        self.conexao.close()


    def bloquear_usuario(self):

        for _ in range(LIMITE_TENTATIVAS):

            registrar_falha(
                self.conexao,
                self.usuario
            )


    def test_usuario_sem_bloqueio(self):

        self.assertFalse(
            verificar_bloqueio(
                self.conexao,
                self.usuario
            )
        )


    def test_primeira_falha(self):

        tentativas = registrar_falha(
            self.conexao,
            self.usuario
        )

        self.assertEqual(tentativas, 1)


    def test_incrementar_tentativas(self):

        for numero in range(1, 4):

            tentativas = registrar_falha(
                self.conexao,
                self.usuario
            )

            self.assertEqual(
                tentativas,
                numero
            )


    def test_antes_do_limite(self):

        for _ in range(LIMITE_TENTATIVAS - 1):

            registrar_falha(
                self.conexao,
                self.usuario
            )

        self.assertFalse(
            verificar_bloqueio(
                self.conexao,
                self.usuario
            )
        )


    def test_bloqueio_no_limite(self):

        self.bloquear_usuario()

        self.assertTrue(
            verificar_bloqueio(
                self.conexao,
                self.usuario
            )
        )


    def test_falha_durante_bloqueio(self):

        self.bloquear_usuario()

        tentativas = registrar_falha(
            self.conexao,
            self.usuario
        )

        self.assertEqual(
            tentativas,
            LIMITE_TENTATIVAS
        )


    def test_desbloqueio_automatico(self):

        self.bloquear_usuario()

        passado = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        )

        self.conexao.execute("""
            UPDATE tentativas_login

            SET bloqueado_ate = ?

            WHERE usuario = ?

        """, (
            passado.isoformat(),
            self.usuario
        ))

        self.assertFalse(
            verificar_bloqueio(
                self.conexao,
                self.usuario
            )
        )

        tentativas = registrar_falha(
            self.conexao,
            self.usuario
        )

        self.assertEqual(tentativas, 1)


    def test_limpar_tentativas(self):

        registrar_falha(
            self.conexao,
            self.usuario
        )

        limpar_tentativas(
            self.conexao,
            self.usuario
        )

        tentativas = registrar_falha(
            self.conexao,
            self.usuario
        )

        self.assertEqual(tentativas, 1)


    def test_bloqueio_individual(self):

        self.bloquear_usuario()

        self.assertFalse(
            verificar_bloqueio(
                self.conexao,
                "admin"
            )
        )


    def test_normalizar_usuario(self):

        self.bloquear_usuario()

        self.assertTrue(
            verificar_bloqueio(
                self.conexao,
                " FINANCEIRO "
            )
        )


if __name__ == "__main__":

    unittest.main()

