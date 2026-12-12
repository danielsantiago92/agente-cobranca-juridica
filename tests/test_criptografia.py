
import unittest

from cryptography.fernet import Fernet

from criptografia import (
    gerar_chave,
    criar_criptografador,
    criptografar_texto,
    descriptografar_texto
)


class TestCriptografia(unittest.TestCase):

    def setUp(self):

        self.chave = gerar_chave()

        self.texto = "Cliente Teste"


    def test_gerar_chave(self):

        chave = gerar_chave()

        self.assertIsInstance(
            chave,
            bytes
        )

        self.assertEqual(
            len(chave),
            44
        )


    def test_chaves_diferentes(self):

        primeira = gerar_chave()

        segunda = gerar_chave()

        self.assertNotEqual(
            primeira,
            segunda
        )


    def test_criar_criptografador(self):

        resultado = criar_criptografador(
            self.chave
        )

        self.assertIsInstance(
            resultado,
            Fernet
        )


    def test_criptografar_texto(self):

        resultado = criptografar_texto(
            self.texto,
            self.chave
        )

        self.assertIsInstance(
            resultado,
            str
        )

        self.assertNotEqual(
            resultado,
            self.texto
        )


    def test_descriptografar_texto(self):

        criptografado = criptografar_texto(
            self.texto,
            self.chave
        )

        recuperado = descriptografar_texto(
            criptografado,
            self.chave
        )

        self.assertEqual(
            recuperado,
            self.texto
        )


    def test_chave_incorreta(self):

        criptografado = criptografar_texto(
            self.texto,
            self.chave
        )

        outra_chave = gerar_chave()

        with self.assertRaises(ValueError):

            descriptografar_texto(
                criptografado,
                outra_chave
            )


    def test_chave_invalida(self):

        with self.assertRaises(ValueError):

            criar_criptografador(
                b"chave_invalida"
            )


    def test_token_invalido(self):

        with self.assertRaises(ValueError):

            descriptografar_texto(
                "token_invalido",
                self.chave
            )


    def test_token_adulterado(self):

        criptografado = criptografar_texto(
            self.texto,
            self.chave
        )

        posicao = len(criptografado) // 2

        caractere = (
            "A"
            if criptografado[posicao] != "A"
            else "B"
        )

        adulterado = (
            criptografado[:posicao]
            + caractere
            + criptografado[posicao + 1:]
        )

        with self.assertRaises(ValueError):

            descriptografar_texto(
                adulterado,
                self.chave
            )


    def test_token_incompleto(self):

        criptografado = criptografar_texto(
            self.texto,
            self.chave
        )

        incompleto = criptografado[:20]

        with self.assertRaises(ValueError):

            descriptografar_texto(
                incompleto,
                self.chave
            )


    def test_texto_vazio(self):

        criptografado = criptografar_texto(
            "",
            self.chave
        )

        recuperado = descriptografar_texto(
            criptografado,
            self.chave
        )

        self.assertEqual(
            recuperado,
            ""
        )


    def test_texto_com_acentos(self):

        texto = "João, cobrança e honorários"

        criptografado = criptografar_texto(
            texto,
            self.chave
        )

        self.assertEqual(
            descriptografar_texto(
                criptografado,
                self.chave
            ),
            texto
        )


    def test_texto_multilinha(self):

        texto = (
            "Cliente Teste\n"
            "Contrato ficticio\n"
            "Saldo: R$ 1500,00"
        )

        criptografado = criptografar_texto(
            texto,
            self.chave
        )

        self.assertEqual(
            descriptografar_texto(
                criptografado,
                self.chave
            ),
            texto
        )


    def test_texto_longo(self):

        texto = "Informacao ficticia " * 10000

        criptografado = criptografar_texto(
            texto,
            self.chave
        )

        self.assertEqual(
            descriptografar_texto(
                criptografado,
                self.chave
            ),
            texto
        )


    def test_criptografias_diferentes(self):

        primeiro = criptografar_texto(
            self.texto,
            self.chave
        )

        segundo = criptografar_texto(
            self.texto,
            self.chave
        )

        self.assertNotEqual(
            primeiro,
            segundo
        )


    def test_criptografar_tipo_invalido(self):

        for valor in (
            None,
            1500,
            True,
            [],
            {},
            b"texto"
        ):

            with self.subTest(valor=valor):

                with self.assertRaises(TypeError):

                    criptografar_texto(
                        valor,
                        self.chave
                    )


    def test_descriptografar_tipo_invalido(self):

        for valor in (
            None,
            1500,
            True,
            [],
            {},
            b"token"
        ):

            with self.subTest(valor=valor):

                with self.assertRaises(TypeError):

                    descriptografar_texto(
                        valor,
                        self.chave
                    )


    def test_token_com_unicode_invalido(self):

        with self.assertRaises(ValueError):

            descriptografar_texto(
                "token_inválido",
                self.chave
            )


if __name__ == "__main__":

    unittest.main()

