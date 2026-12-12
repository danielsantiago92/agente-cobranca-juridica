
import os
import unittest

from criptografia import (
    gerar_chave,
    criptografar_texto,
    descriptografar_texto
)

from recuperacao_chave import (
    VERSAO,
    TAMANHO_SALT,
    validar_senha_recuperacao,
    derivar_chave,
    proteger_chave_recuperacao,
    recuperar_chave_protegida
)


class TestRecuperacaoChave(unittest.TestCase):

    def setUp(self):

        self.chave = gerar_chave()

        self.senha = (
            "SenhaFicticiaParaTeste2026!"
        )

        self.salt = os.urandom(
            TAMANHO_SALT
        )


    def test_senha_valida(self):

        validar_senha_recuperacao(
            self.senha
        )


    def test_senha_curta(self):

        with self.assertRaises(ValueError):

            validar_senha_recuperacao(
                "123456"
            )


    def test_senha_vazia(self):

        with self.assertRaises(ValueError):

            validar_senha_recuperacao("")


    def test_senha_apenas_espacos(self):

        with self.assertRaises(ValueError):

            validar_senha_recuperacao(
                " " * 20
            )


    def test_tipo_senha_invalido(self):

        for valor in (
            None,
            123456,
            True,
            [],
            {}
        ):

            with self.subTest(valor=valor):

                with self.assertRaises(TypeError):

                    validar_senha_recuperacao(
                        valor
                    )


    def test_derivar_chave(self):

        chave = derivar_chave(
            self.senha,
            self.salt
        )

        self.assertIsInstance(
            chave,
            bytes
        )

        self.assertEqual(
            len(chave),
            44
        )


    def test_derivacao_consistente(self):

        primeira = derivar_chave(
            self.senha,
            self.salt
        )

        segunda = derivar_chave(
            self.senha,
            self.salt
        )

        self.assertEqual(
            primeira,
            segunda
        )


    def test_salts_diferentes(self):

        primeira = derivar_chave(
            self.senha,
            b"a" * TAMANHO_SALT
        )

        segunda = derivar_chave(
            self.senha,
            b"b" * TAMANHO_SALT
        )

        self.assertNotEqual(
            primeira,
            segunda
        )


    def test_salt_invalido(self):

        with self.assertRaises(ValueError):

            derivar_chave(
                self.senha,
                b"123"
            )


    def test_tipo_salt_invalido(self):

        with self.assertRaises(TypeError):

            derivar_chave(
                self.senha,
                "salt_invalido"
            )


    def test_proteger_chave(self):

        protegido = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        self.assertIsInstance(
            protegido,
            bytes
        )

        self.assertNotEqual(
            protegido,
            self.chave
        )


    def test_recuperar_chave(self):

        protegido = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        recuperado = recuperar_chave_protegida(
            protegido,
            self.senha
        )

        self.assertEqual(
            recuperado,
            self.chave
        )


    def test_senha_incorreta(self):

        protegido = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        with self.assertRaises(ValueError):

            recuperar_chave_protegida(
                protegido,
                "SenhaIncorretaParaTeste!"
            )


    def test_versao_conteudo(self):

        protegido = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        self.assertTrue(
            protegido.startswith(VERSAO)
        )


    def test_versao_invalida(self):

        protegido = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        adulterado = (
            b"REC9"
            + protegido[len(VERSAO):]
        )

        with self.assertRaises(ValueError):

            recuperar_chave_protegida(
                adulterado,
                self.senha
            )


    def test_conteudo_vazio(self):

        with self.assertRaises(ValueError):

            recuperar_chave_protegida(
                b"",
                self.senha
            )


    def test_conteudo_incompleto(self):

        with self.assertRaises(ValueError):

            recuperar_chave_protegida(
                VERSAO + self.salt,
                self.senha
            )


    def test_tipo_conteudo_invalido(self):

        with self.assertRaises(TypeError):

            recuperar_chave_protegida(
                "conteudo_invalido",
                self.senha
            )


    def test_conteudo_adulterado(self):

        protegido = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        adulterado = bytearray(
            protegido
        )

        posicao = (
            len(VERSAO)
            + TAMANHO_SALT
            + 20
        )

        adulterado[posicao] = (
            ord("A")
            if adulterado[posicao] != ord("A")
            else ord("B")
        )

        with self.assertRaises(ValueError):

            recuperar_chave_protegida(
                bytes(adulterado),
                self.senha
            )


    def test_chave_mestra_invalida(self):

        with self.assertRaises(ValueError):

            proteger_chave_recuperacao(
                b"chave_invalida",
                self.senha
            )


    def test_protecoes_diferentes(self):

        primeiro = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        segundo = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        self.assertNotEqual(
            primeiro,
            segundo
        )


    def test_integracao_criptografia(self):

        texto = "Honorarios ficticios"

        criptografado = criptografar_texto(
            texto,
            self.chave
        )

        protegido = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        chave_recuperada = (
            recuperar_chave_protegida(
                protegido,
                self.senha
            )
        )

        recuperado = descriptografar_texto(
            criptografado,
            chave_recuperada
        )

        self.assertEqual(
            recuperado,
            texto
        )


if __name__ == "__main__":

    unittest.main()


