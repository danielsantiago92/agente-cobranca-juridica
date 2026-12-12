
import unittest

from unittest.mock import patch

from mensagens import (
    montar_mensagem,
    validar_mensagem,
    gerar_mensagem_inteligente,
    escolher_abordagem
)


class TestMensagens(unittest.TestCase):

    def setUp(self):

        self.parcela = {
            "nome": "Cliente Teste",
            "saldo_centavos": 50000,
            "data_vencimento": "2026-11-01",
            "dias_atraso": 30,
            "cobranca_permitida": True
        }

    def test_valor_correto(self):

        mensagem = montar_mensagem(
            self.parcela, "CORDIAL"
        )

        self.assertIn("R$ 500,00", mensagem)

    def test_vencimento_correto(self):

        mensagem = montar_mensagem(
            self.parcela, "CORDIAL"
        )

        self.assertIn("01/11/2026", mensagem)

    def test_mensagem_valida(self):

        for abordagem in (
            "CORDIAL", "ACOLHEDORA", "OBJETIVA"
        ):

            mensagem = montar_mensagem(
                self.parcela, abordagem
            )

            self.assertTrue(
                validar_mensagem(
                    self.parcela, mensagem
                )
            )

    def test_valor_alterado(self):

        mensagem = montar_mensagem(
            self.parcela, "CORDIAL"
        )

        mensagem = mensagem.replace(
            "R$ 500,00", "R$ 900,00"
        )

        self.assertFalse(
            validar_mensagem(
                self.parcela, mensagem
            )
        )

    def test_cobranca_bloqueada(self):

        self.parcela["cobranca_permitida"] = False

        with self.assertRaises(ValueError):

            gerar_mensagem_inteligente(
                self.parcela
            )

    @patch("mensagens.consultar_ia")
    def test_escolha_ia(self, mock_ia):

        mock_ia.return_value = "ACOLHEDORA"

        mensagem = gerar_mensagem_inteligente(
            self.parcela
        )

        self.assertEqual(
            mensagem,
            montar_mensagem(
                self.parcela, "ACOLHEDORA"
            )
        )

        mock_ia.assert_called_once()

    @patch("mensagens.consultar_ia")
    def test_fallback(self, mock_ia):

        mock_ia.return_value = "RESPOSTA INVALIDA"

        self.assertEqual(
            escolher_abordagem(30),
            "CORDIAL"
        )


if __name__ == "__main__":
    unittest.main()
