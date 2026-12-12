
import unittest

from privacidade import (
    mascarar_nome,
    mascarar_cpf,
    mascarar_telefone,
    mascarar_email,
    proteger_cliente
)


class TestPrivacidade(unittest.TestCase):

    def test_mascarar_nome(self):

        self.assertEqual(
            mascarar_nome("João Silva"),
            "J*** S***"
        )


    def test_nome_completo(self):

        self.assertEqual(
            mascarar_nome("João Pedro da Silva"),
            "J*** P*** D*** S***"
        )


    def test_nome_com_espacos(self):

        self.assertEqual(
            mascarar_nome("  João   Silva  "),
            "J*** S***"
        )


    def test_nome_vazio(self):

        self.assertEqual(
            mascarar_nome(""),
            ""
        )


    def test_mascarar_cpf(self):

        self.assertEqual(
            mascarar_cpf("123.456.789-00"),
            "***.***.789-**"
        )


    def test_cpf_sem_formatacao(self):

        self.assertEqual(
            mascarar_cpf("12345678900"),
            "***.***.789-**"
        )


    def test_cpf_invalido(self):

        self.assertEqual(
            mascarar_cpf("123"),
            "***"
        )


    def test_mascarar_telefone(self):

        self.assertEqual(
            mascarar_telefone("+55 21 99999-1234"),
            "***1234"
        )


    def test_telefone_invalido(self):

        self.assertEqual(
            mascarar_telefone("123"),
            "***"
        )


    def test_mascarar_email(self):

        self.assertEqual(
            mascarar_email("joao@example.com"),
            "j***@***"
        )


    def test_email_invalido(self):

        self.assertEqual(
            mascarar_email("email_invalido"),
            "***"
        )


    def test_email_sem_usuario(self):

        self.assertEqual(
            mascarar_email("@example.com"),
            "***"
        )


    def test_email_sem_dominio(self):

        self.assertEqual(
            mascarar_email("joao@"),
            "***"
        )


    def test_valores_nulos(self):

        funcoes = (
            mascarar_nome,
            mascarar_cpf,
            mascarar_telefone,
            mascarar_email
        )

        for funcao in funcoes:

            with self.subTest(funcao=funcao.__name__):

                self.assertEqual(
                    funcao(None),
                    ""
                )


    def test_proteger_cliente(self):

        cliente = {
            "id_cliente": 1,
            "nome": "João Silva",
            "cpf": "123.456.789-00",
            "telefone": "+55 21 99999-1234",
            "email": "joao@example.com"
        }

        protegido = proteger_cliente(cliente)

        esperado = {
            "id_cliente": 1,
            "nome": "J*** S***",
            "cpf": "***.***.789-**",
            "telefone": "***1234",
            "email": "j***@***"
        }

        self.assertEqual(
            protegido,
            esperado
        )


    def test_preservar_cliente_original(self):

        cliente = {
            "nome": "João Silva",
            "email": "joao@example.com"
        }

        original = cliente.copy()

        proteger_cliente(cliente)

        self.assertEqual(
            cliente,
            original
        )


    def test_cliente_com_campos_ausentes(self):

        cliente = {
            "id_cliente": 1,
            "nome": "João Silva"
        }

        protegido = proteger_cliente(cliente)

        self.assertEqual(
            protegido,
            {
                "id_cliente": 1,
                "nome": "J*** S***"
            }
        )


    def test_cliente_vazio(self):

        self.assertEqual(
            proteger_cliente({}),
            {}
        )


if __name__ == "__main__":

    unittest.main()
