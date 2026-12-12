import unittest

from criptografia import gerar_chave

from dados_protegidos import (
    proteger_registro,
    recuperar_registro
)

class TestDadosProtegidos(unittest.TestCase):

    def setUp(self):

        self.chave = gerar_chave()

        self.registro = {
            "id_cliente": 1,
            "nome": "Cliente Teste",
            "telefone": "+5521999991234",
            "email": "teste@example.com",
            "mensagem": "Mensagem de teste",
            "saldo_centavos": 50000
        }

    def test_criptografia(self):

        protegido = proteger_registro(
            self.registro,
            chave=self.chave
        )

        for campo in (
            "nome",
            "telefone",
            "email",
            "mensagem"
        ):

            self.assertNotEqual(
                protegido[campo],
                self.registro[campo]
            )

    def test_recuperacao(self):

        protegido = proteger_registro(
            self.registro,
            chave=self.chave
        )

        recuperado = recuperar_registro(
            protegido,
            chave=self.chave
        )

        self.assertEqual(
            recuperado,
            self.registro
        )

    def test_campos_nao_protegidos(self):

        protegido = proteger_registro(
            self.registro,
            chave=self.chave
        )

        self.assertEqual(
            protegido["id_cliente"], 1
        )

        self.assertEqual(
            protegido["saldo_centavos"], 50000
        )

    def test_valor_nulo(self):

        protegido = proteger_registro(
            {"telefone": None},
            chave=self.chave
        )

        self.assertIsNone(
            protegido["telefone"]
        )

        recuperado = recuperar_registro(
            protegido,
            chave=self.chave
        )

        self.assertIsNone(
            recuperado["telefone"]
        )

    def test_chave_incorreta(self):

        protegido = proteger_registro(
            self.registro,
            chave=self.chave
        )

        with self.assertRaises(ValueError):

            recuperar_registro(
                protegido,
                chave=gerar_chave()
            )

    def test_texto_sem_criptografia(self):

        with self.assertRaises(ValueError):

            recuperar_registro(
                {"nome": "Texto comum"},
                chave=self.chave
            )

    def test_preservar_registro_original(self):

        original = self.registro.copy()

        proteger_registro(
            self.registro,
            chave=self.chave
        )

        self.assertEqual(
            self.registro,
            original
        )

if __name__ == "__main__":

    unittest.main()

    