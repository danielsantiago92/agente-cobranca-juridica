
import unittest

from unittest.mock import patch

from criptografia import (
    gerar_chave,
    criptografar_texto,
    descriptografar_texto
)

from armazenamento_chave import (
    VERSAO,
    validar_chave,
    proteger_chave,
    chave_esta_protegida,
    recuperar_chave,
    validar_protecao
)


class TestArmazenamentoChave(unittest.TestCase):

    def setUp(self):

        self.chave = gerar_chave()


    def test_validar_chave(self):

        self.assertTrue(
            validar_chave(self.chave)
        )


    def test_chave_tipo_invalido(self):

        with self.assertRaises(TypeError):

            validar_chave("chave_invalida")


    def test_chave_vazia(self):

        with self.assertRaises(ValueError):

            validar_chave(b"")


    def test_chave_tamanho_invalido(self):

        with self.assertRaises(ValueError):

            validar_chave(b"123456")


    def test_chave_conteudo_invalido(self):

        with self.assertRaises(ValueError):

            validar_chave(b"!" * 44)


    def test_proteger_chave(self):

        protegido = proteger_chave(
            self.chave
        )

        self.assertIsInstance(
            protegido,
            bytes
        )

        self.assertNotEqual(
            protegido,
            self.chave
        )


    def test_identificador_versao(self):

        protegido = proteger_chave(
            self.chave
        )

        self.assertTrue(
            protegido.startswith(VERSAO)
        )


    def test_identificar_chave_protegida(self):

        protegido = proteger_chave(
            self.chave
        )

        self.assertTrue(
            chave_esta_protegida(protegido)
        )


    def test_identificar_chave_sem_protecao(self):

        self.assertFalse(
            chave_esta_protegida(self.chave)
        )


    def test_identificar_tipo_invalido(self):

        self.assertFalse(
            chave_esta_protegida("invalido")
        )


    def test_identificar_conteudo_vazio(self):

        self.assertFalse(
            chave_esta_protegida(b"")
        )


    def test_identificador_sem_conteudo(self):

        self.assertFalse(
            chave_esta_protegida(VERSAO)
        )


    def test_recuperar_chave(self):

        protegido = proteger_chave(
            self.chave
        )

        recuperado = recuperar_chave(
            protegido
        )

        self.assertEqual(
            recuperado,
            self.chave
        )


    def test_recuperar_tipo_invalido(self):

        with self.assertRaises(TypeError):

            recuperar_chave("invalido")


    def test_recuperar_chave_sem_protecao(self):

        with self.assertRaises(ValueError):

            recuperar_chave(self.chave)


    def test_recuperar_versao_invalida(self):

        protegido = proteger_chave(
            self.chave
        )

        adulterado = (
            b"DPAPI2"
            + protegido[len(VERSAO):]
        )

        with self.assertRaises(ValueError):

            recuperar_chave(adulterado)


    def test_recuperar_conteudo_truncado(self):

        protegido = proteger_chave(
            self.chave
        )

        truncado = protegido[:20]

        with self.assertRaises(ValueError):

            recuperar_chave(truncado)


    def test_recuperar_conteudo_invalido(self):

        conteudo = VERSAO + b"invalido"

        with self.assertRaises(ValueError):

            recuperar_chave(conteudo)


    def test_validar_protecao(self):

        protegido = proteger_chave(
            self.chave
        )

        self.assertTrue(
            validar_protecao(
                self.chave,
                protegido
            )
        )


    def test_validar_chave_diferente(self):

        outra_chave = gerar_chave()

        protegido = proteger_chave(
            outra_chave
        )

        self.assertFalse(
            validar_protecao(
                self.chave,
                protegido
            )
        )


    def test_integracao_fernet(self):

        texto = "Informacao confidencial ficticia"

        criptografado = criptografar_texto(
            texto,
            self.chave
        )

        protegido = proteger_chave(
            self.chave
        )

        recuperado = recuperar_chave(
            protegido
        )

        resultado = descriptografar_texto(
            criptografado,
            recuperado
        )

        self.assertEqual(
            resultado,
            texto
        )


    def test_protecao_nao_deterministica(self):

        primeira = proteger_chave(
            self.chave
        )

        segunda = proteger_chave(
            self.chave
        )

        self.assertNotEqual(
            primeira,
            segunda
        )

        self.assertEqual(
            recuperar_chave(primeira),
            recuperar_chave(segunda)
        )


    def test_falha_na_protecao(self):

        with patch(
            "armazenamento_chave.proteger_dados",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

                proteger_chave(self.chave)


    def test_falha_na_recuperacao(self):

        protegido = proteger_chave(
            self.chave
        )

        with patch(
            "armazenamento_chave.recuperar_dados",
            side_effect=ValueError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(ValueError):

                recuperar_chave(protegido)


    def test_rejeitar_chave_recuperada_invalida(self):

        protegido = proteger_chave(
            self.chave
        )

        with patch(
            "armazenamento_chave.recuperar_dados",
            return_value=b"chave_invalida"
        ):

            with self.assertRaises(ValueError):

                recuperar_chave(protegido)


if __name__ == "__main__":

    unittest.main()

