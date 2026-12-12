
import json
import unittest

from types import SimpleNamespace
from unittest.mock import patch

from ia import consultar_ia

from privacidade_ia import (
    preparar_contexto_ia
)

class TestIntegracaoIA(unittest.TestCase):

    def configurar_resposta(
        self,
        mock_groq,
        conteudo,
        motivo="stop"
    ):

        resposta = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason=motivo,
                    message=SimpleNamespace(
                        content=conteudo
                    )
                )
            ]
        )

        cliente = mock_groq.return_value

        cliente.chat.completions.create.return_value = (
            resposta
        )

        return cliente

    @patch("ia.Groq")
    def test_contexto_inseguro_bloqueado(
        self,
        mock_groq
    ):

        contexto = {
            "categoria_atraso": "RECENTE",
            "nome": "Cliente Teste"
        }

        with self.assertRaises(ValueError):

            consultar_ia(contexto)

        mock_groq.assert_not_called()

    @patch("ia.Groq")
    @patch.dict(
        "os.environ",
        {"GROQ_API_KEY": "chave-ficticia"}
    )
    def test_dados_enviados_api(
        self,
        mock_groq
    ):

        cliente = self.configurar_resposta(
            mock_groq,
            "CORDIAL"
        )

        consultar_ia(
            preparar_contexto_ia(15)
        )

        argumentos = (
            cliente.chat.completions.create
            .call_args.kwargs
        )

        mensagem = argumentos["messages"][1]

        self.assertEqual(
            json.loads(mensagem["content"]),
            {
                "categoria_atraso":
                    "INTERMEDIARIO"
            }
        )

    @patch("ia.Groq")
    @patch.dict(
        "os.environ",
        {"GROQ_API_KEY": "chave-ficticia"}
    )
    def test_abordagem_valida(
        self,
        mock_groq
    ):

        for abordagem in (
            "CORDIAL",
            "ACOLHEDORA",
            "OBJETIVA"
        ):

            with self.subTest(
                abordagem=abordagem
            ):

                self.configurar_resposta(
                    mock_groq,
                    abordagem
                )

                self.assertEqual(
                    consultar_ia(
                        preparar_contexto_ia(3)
                    ),
                    abordagem
                )

    @patch("ia.Groq")
    @patch.dict(
        "os.environ",
        {"GROQ_API_KEY": "chave-ficticia"}
    )
    def test_abordagem_invalida(
        self,
        mock_groq
    ):

        self.configurar_resposta(
            mock_groq,
            "AMEACADORA"
        )

        with self.assertRaises(ValueError):

            consultar_ia(
                preparar_contexto_ia(15)
            )

    @patch("ia.Groq")
    @patch.dict(
        "os.environ",
        {"GROQ_API_KEY": "chave-ficticia"}
    )
    def test_resposta_vazia(
        self,
        mock_groq
    ):

        self.configurar_resposta(
            mock_groq,
            None
        )

        with self.assertRaises(ValueError):

            consultar_ia(
                preparar_contexto_ia(15)
            )

    @patch("ia.Groq")
    @patch.dict(
        "os.environ",
        {"GROQ_API_KEY": "chave-ficticia"}
    )
    def test_resposta_incompleta(
        self,
        mock_groq
    ):

        self.configurar_resposta(
            mock_groq,
            "CORDIAL",
            "length"
        )

        with self.assertRaises(ValueError):

            consultar_ia(
                preparar_contexto_ia(15)
            )

    @patch("ia.Groq")
    @patch.dict(
        "os.environ",
        {"GROQ_API_KEY": ""}
    )
    def test_chave_ausente(
        self,
        mock_groq
    ):

        with self.assertRaises(ValueError):

            consultar_ia(
                preparar_contexto_ia(15)
            )

        mock_groq.assert_not_called()

if __name__ == "__main__":

    unittest.main()

    