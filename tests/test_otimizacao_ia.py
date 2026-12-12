import unittest

from unittest.mock import patch

from ia import consultar_ia
from mensagens import escolher_abordagem


class TestOtimizacaoIA(unittest.TestCase):

    def test_ia_desabilitada(self):

        with patch.dict(
            "os.environ",
            {"IA_HABILITADA": "false"}
        ), patch("ia.Groq") as groq:

            resultado = consultar_ia({
                "categoria_atraso": "RECENTE"
            })

            self.assertEqual(resultado, "CORDIAL")
            groq.assert_not_called()

    def test_cache_mesma_categoria(self):

        cache = {}

        with patch(
            "mensagens.consultar_ia",
            return_value="ACOLHEDORA"
        ) as ia:

            primeiro = escolher_abordagem(10, cache)
            segundo = escolher_abordagem(20, cache)

            self.assertEqual(primeiro, "ACOLHEDORA")
            self.assertEqual(segundo, "ACOLHEDORA")

            ia.assert_called_once()

    def test_limite_tres_consultas(self):

        cache = {}

        with patch(
            "mensagens.consultar_ia",
            return_value="CORDIAL"
        ) as ia:

            for dias in range(1, 101):

                escolher_abordagem(dias, cache)

            self.assertEqual(ia.call_count, 3)
            self.assertEqual(len(cache), 3)

    def test_cache_em_caso_de_falha(self):

        cache = {}

        with patch(
            "mensagens.consultar_ia",
            side_effect=ValueError
        ) as ia:

            primeiro = escolher_abordagem(10, cache)
            segundo = escolher_abordagem(20, cache)

            self.assertEqual(primeiro, "CORDIAL")
            self.assertEqual(segundo, "CORDIAL")

            ia.assert_called_once()

    def test_resposta_sem_escolhas(self):

        with patch.dict(
            "os.environ",
            {
                "IA_HABILITADA": "true",
                "GROQ_API_KEY": "chave-teste"
            }
        ), patch("ia.Groq") as groq:

            cliente = groq.return_value

            cliente.chat.completions.create.return_value.choices = []

            with self.assertRaises(ValueError):

                consultar_ia({
                    "categoria_atraso": "RECENTE"
                })

    def test_configuracao_cliente(self):

        with patch.dict(
            "os.environ",
            {
                "IA_HABILITADA": "true",
                "GROQ_API_KEY": "chave-teste"
            }
        ), patch("ia.Groq") as groq:

            cliente = groq.return_value

            cliente.chat.completions.create.return_value.choices = []

            with self.assertRaises(ValueError):

                consultar_ia({
                    "categoria_atraso": "RECENTE"
                })

            groq.assert_called_once_with(
                api_key="chave-teste",
                timeout=15.0,
                max_retries=0
            )


if __name__ == "__main__":
    unittest.main()

    