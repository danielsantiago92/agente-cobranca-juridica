import unittest

from unittest.mock import patch

from criptografia import gerar_chave

from migrar_chave import (
    validar_chave_esperada
)


class TestChaveEsperada(unittest.TestCase):

    def setUp(self):

        self.chave = gerar_chave()

        self.outra_chave = gerar_chave()

    def test_chaves_iguais(self):

        resultado = validar_chave_esperada(
            self.chave,
            self.chave
        )

        self.assertIs(
            resultado,
            True
        )

    def test_chaves_diferentes(self):

        with self.assertRaises(RuntimeError):

            validar_chave_esperada(
                self.chave,
                self.outra_chave
            )

    def test_chave_atual_vazia(self):

        with self.assertRaises(ValueError):

            validar_chave_esperada(
                b"",
                self.chave
            )

    def test_chave_esperada_vazia(self):

        with self.assertRaises(ValueError):

            validar_chave_esperada(
                self.chave,
                b""
            )

    def test_chave_atual_invalida(self):

        with self.assertRaises(ValueError):

            validar_chave_esperada(
                b"Chave invalida",
                self.chave
            )

    def test_chave_esperada_invalida(self):

        with self.assertRaises(ValueError):

            validar_chave_esperada(
                self.chave,
                b"Chave invalida"
            )

    def test_chave_atual_tipo_invalido(self):

        with self.assertRaises(
            (TypeError, ValueError)
        ):

            validar_chave_esperada(
                self.chave.decode(),
                self.chave
            )

    def test_chave_esperada_tipo_invalido(self):

        with self.assertRaises(
            (TypeError, ValueError)
        ):

            validar_chave_esperada(
                self.chave,
                self.chave.decode()
            )

    def test_duas_chaves_invalidas_iguais(self):

        invalida = b"Chave invalida"

        with self.assertRaises(ValueError):

            validar_chave_esperada(
                invalida,
                invalida
            )

    def test_utilizar_comparacao_segura(self):

        with patch(
            "migrar_chave.hmac.compare_digest",
            return_value=True
        ) as comparar:

            resultado = validar_chave_esperada(
                self.chave,
                self.chave
            )

            comparar.assert_called_once_with(
                self.chave,
                self.chave
            )

        self.assertIs(
            resultado,
            True
        )

    def test_chave_invalida_impede_comparacao(self):

        with patch(
            "migrar_chave.hmac.compare_digest"
        ) as comparar:

            with self.assertRaises(ValueError):

                validar_chave_esperada(
                    self.chave,
                    b"Chave invalida"
                )

            comparar.assert_not_called()

    def test_erro_nao_expoe_chaves(self):

        with self.assertRaises(
            RuntimeError
        ) as contexto:

            validar_chave_esperada(
                self.chave,
                self.outra_chave
            )

        mensagem = str(
            contexto.exception
        )

        self.assertNotIn(
            self.chave.decode(),
            mensagem
        )

        self.assertNotIn(
            self.outra_chave.decode(),
            mensagem
        )


if __name__ == "__main__":

    unittest.main()
