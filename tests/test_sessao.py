
import unittest

from datetime import datetime, timedelta, timezone

from sessao import (
    iniciar_sessao,
    registrar_atividade,
    verificar_expiracao,
    encerrar_sessao,
    MINUTOS_INATIVIDADE,
    HORAS_SESSAO
)


class TestSessao(unittest.TestCase):

    def setUp(self):

        self.estado = {}

        iniciar_sessao(self.estado)


    def test_iniciar_sessao(self):

        self.assertIn(
            "inicio_sessao",
            self.estado
        )

        self.assertIn(
            "ultima_atividade",
            self.estado
        )


    def test_sessao_valida(self):

        self.assertFalse(
            verificar_expiracao(self.estado)
        )


    def test_sessao_sem_dados(self):

        self.assertTrue(
            verificar_expiracao({})
        )


    def test_expiracao_por_inatividade(self):

        self.estado["ultima_atividade"] = (
            datetime.now(timezone.utc)
            - timedelta(
                minutes=MINUTOS_INATIVIDADE + 1
            )
        )

        self.assertTrue(
            verificar_expiracao(self.estado)
        )


    def test_expiracao_por_duracao(self):

        self.estado["inicio_sessao"] = (
            datetime.now(timezone.utc)
            - timedelta(
                hours=HORAS_SESSAO + 1
            )
        )

        self.assertTrue(
            verificar_expiracao(self.estado)
        )


    def test_registrar_atividade(self):

        anterior = (
            datetime.now(timezone.utc)
            - timedelta(minutes=10)
        )

        self.estado["ultima_atividade"] = anterior

        registrar_atividade(self.estado)

        self.assertGreater(
            self.estado["ultima_atividade"],
            anterior
        )


    def test_encerrar_sessao(self):

        self.estado["usuario_logado"] = {
            "usuario": "admin"
        }

        encerrar_sessao(self.estado)

        self.assertEqual(
            self.estado,
            {}
        )


if __name__ == "__main__":

    unittest.main()
