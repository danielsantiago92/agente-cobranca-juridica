
import io
import logging
import unittest

from logs_seguros import (
    sanitizar_log,
    FormatadorSeguro
)


class TestLogsSeguros(unittest.TestCase):

    def test_log_normal(self):

        mensagem = "Automação iniciada."

        self.assertEqual(
            sanitizar_log(mensagem),
            mensagem
        )


    def test_ocultar_email(self):

        resultado = sanitizar_log(
            "Email: joao@example.com"
        )

        self.assertNotIn(
            "joao@example.com",
            resultado
        )

        self.assertIn(
            "[EMAIL OCULTADO]",
            resultado
        )


    def test_ocultar_cpf_formatado(self):

        resultado = sanitizar_log(
            "CPF: 123.456.789-00"
        )

        self.assertNotIn(
            "123.456.789-00",
            resultado
        )


    def test_ocultar_cpf_sem_formatacao(self):

        resultado = sanitizar_log(
            "CPF: 12345678900"
        )

        self.assertNotIn(
            "12345678900",
            resultado
        )


    def test_ocultar_telefone(self):

        resultado = sanitizar_log(
            "Telefone: +55 (21) 99999-1234"
        )

        self.assertNotIn(
            "99999-1234",
            resultado
        )


    def test_ocultar_senha(self):

        resultado = sanitizar_log(
            "senha=SenhaFicticia123"
        )

        self.assertNotIn(
            "SenhaFicticia123",
            resultado
        )


    def test_ocultar_password(self):

        resultado = sanitizar_log(
            "password=SenhaFicticia123"
        )

        self.assertNotIn(
            "SenhaFicticia123",
            resultado
        )


    def test_ocultar_chave_api(self):

        resultado = sanitizar_log(
            "GROQ_API_KEY=gsk_chaveficticia"
        )

        self.assertNotIn(
            "gsk_chaveficticia",
            resultado
        )


    def test_ocultar_chave_isolada(self):

        resultado = sanitizar_log(
            "Credencial gsk_chaveficticia"
        )

        self.assertNotIn(
            "gsk_chaveficticia",
            resultado
        )


    def test_ocultar_token(self):

        resultado = sanitizar_log(
            "Token: token_ficticio"
        )

        self.assertNotIn(
            "token_ficticio",
            resultado
        )


    def test_ocultar_bearer(self):

        resultado = sanitizar_log(
            "Bearer token_ficticio"
        )

        self.assertNotIn(
            "token_ficticio",
            resultado
        )


    def test_multiplos_dados_sensiveis(self):

        mensagem = (
            "Email: joao@example.com | "
            "CPF: 123.456.789-00 | "
            "Telefone: +55 (21) 99999-1234"
        )

        resultado = sanitizar_log(mensagem)

        for dado in (
            "joao@example.com",
            "123.456.789-00",
            "99999-1234"
        ):

            with self.subTest(dado=dado):

                self.assertNotIn(
                    dado,
                    resultado
                )


    def test_preservar_indicadores(self):

        mensagem = "Cobranças processadas: 7"

        self.assertEqual(
            sanitizar_log(mensagem),
            mensagem
        )


    def test_mensagem_vazia(self):

        self.assertEqual(
            sanitizar_log(""),
            ""
        )


    def test_maiusculas_minusculas(self):

        resultado = sanitizar_log(
            "SENHA=SenhaFicticia123"
        )

        self.assertNotIn(
            "SenhaFicticia123",
            resultado
        )


    def test_formatador_seguro(self):

        registro = logging.LogRecord(
            name="teste",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Email: %s",
            args=("joao@example.com",),
            exc_info=None
        )

        formatador = FormatadorSeguro(
            "%(levelname)s - %(message)s"
        )

        resultado = formatador.format(
            registro
        )

        self.assertEqual(
            resultado,
            "INFO - Email: [EMAIL OCULTADO]"
        )


    def test_integracao_logging(self):

        saida = io.StringIO()

        logger = logging.Logger(
            "teste_integracao"
        )

        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler(
            saida
        )

        handler.setFormatter(
            FormatadorSeguro(
                "%(levelname)s - %(message)s"
            )
        )

        logger.addHandler(handler)

        try:

            logger.info(
                "Email: %s",
                "joao@example.com"
            )

            resultado = saida.getvalue()

            self.assertNotIn(
                "joao@example.com",
                resultado
            )

            self.assertIn(
                "[EMAIL OCULTADO]",
                resultado
            )

        finally:

            logger.removeHandler(handler)

            handler.close()

            saida.close()


    def test_proteger_excecao(self):

        saida = io.StringIO()

        logger = logging.Logger(
            "teste_excecao"
        )

        handler = logging.StreamHandler(
            saida
        )

        handler.setFormatter(
            FormatadorSeguro(
                "%(levelname)s - %(message)s"
            )
        )

        logger.addHandler(handler)

        try:

            try:

                raise ValueError(
                    "Email: joao@example.com"
                )

            except ValueError:

                logger.exception(
                    "Falha na operação."
                )

            resultado = saida.getvalue()

            self.assertNotIn(
                "joao@example.com",
                resultado
            )

            self.assertIn(
                "[EMAIL OCULTADO]",
                resultado
            )

            self.assertIn(
                "ValueError",
                resultado
            )

        finally:

            logger.removeHandler(handler)

            handler.close()

            saida.close()


if __name__ == "__main__":

    unittest.main()

