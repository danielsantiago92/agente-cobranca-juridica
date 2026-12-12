
import unittest

from criptografia import (
    gerar_chave,
    criptografar_texto,
    descriptografar_texto
)

from protecao_windows import (
    proteger_dados,
    recuperar_dados
)


class TestProtecaoWindows(unittest.TestCase):

    def setUp(self):

        self.dados = b"Informacao ficticia"


    def test_proteger_dados(self):

        protegido = proteger_dados(
            self.dados
        )

        self.assertIsInstance(
            protegido,
            bytes
        )

        self.assertNotEqual(
            protegido,
            self.dados
        )


    def test_recuperar_dados(self):

        protegido = proteger_dados(
            self.dados
        )

        recuperado = recuperar_dados(
            protegido
        )

        self.assertEqual(
            recuperado,
            self.dados
        )


    def test_dados_invalidos(self):

        with self.assertRaises(ValueError):

            recuperar_dados(
                b"dados_invalidos"
            )


    def test_proteger_dados_vazios(self):

        with self.assertRaises(ValueError):

            proteger_dados(b"")


    def test_recuperar_dados_vazios(self):

        with self.assertRaises(ValueError):

            recuperar_dados(b"")


    def test_proteger_tipo_invalido(self):

        for valor in (
            None,
            "texto",
            100,
            True,
            [],
            {}
        ):

            with self.subTest(valor=valor):

                with self.assertRaises(TypeError):

                    proteger_dados(valor)


    def test_recuperar_tipo_invalido(self):

        for valor in (
            None,
            "texto",
            100,
            True,
            [],
            {}
        ):

            with self.subTest(valor=valor):

                with self.assertRaises(TypeError):

                    recuperar_dados(valor)


    def test_dados_incompletos(self):

        protegido = proteger_dados(
            self.dados
        )

        incompleto = protegido[:20]

        with self.assertRaises(ValueError):

            recuperar_dados(incompleto)


    def test_dados_adulterados(self):

        protegido = bytearray(
            proteger_dados(self.dados)
        )

        protegido[-1] ^= 1

        with self.assertRaises(ValueError):

            recuperar_dados(
                bytes(protegido)
            )


    def test_texto_com_acentos(self):

        original = (
            "João, cobrança e honorários"
            .encode("utf-8")
        )

        protegido = proteger_dados(
            original
        )

        recuperado = recuperar_dados(
            protegido
        )

        self.assertEqual(
            recuperado,
            original
        )


    def test_dados_binarios(self):

        original = bytes(range(256))

        protegido = proteger_dados(
            original
        )

        self.assertEqual(
            recuperar_dados(protegido),
            original
        )


    def test_dados_longos(self):

        original = (
            b"Informacao ficticia " * 10000
        )

        protegido = proteger_dados(
            original
        )

        self.assertEqual(
            recuperar_dados(protegido),
            original
        )


    def test_protecoes_diferentes(self):

        primeiro = proteger_dados(
            self.dados
        )

        segundo = proteger_dados(
            self.dados
        )

        self.assertNotEqual(
            primeiro,
            segundo
        )


    def test_proteger_chave_fernet(self):

        chave = gerar_chave()

        protegida = proteger_dados(
            chave
        )

        self.assertNotEqual(
            protegida,
            chave
        )

        recuperada = recuperar_dados(
            protegida
        )

        self.assertEqual(
            recuperada,
            chave
        )


    def test_integracao_fernet_dpapi(self):

        chave = gerar_chave()

        texto = "Honorarios ficticios"

        criptografado = criptografar_texto(
            texto,
            chave
        )

        chave_protegida = proteger_dados(
            chave
        )

        chave_recuperada = recuperar_dados(
            chave_protegida
        )

        texto_recuperado = (
            descriptografar_texto(
                criptografado,
                chave_recuperada
            )
        )

        self.assertEqual(
            texto_recuperado,
            texto
        )


if __name__ == "__main__":

    unittest.main()


