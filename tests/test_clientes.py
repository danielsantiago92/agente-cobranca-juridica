
import unittest
import sqlite3

from clientes import (
    consultar_clientes,
    normalizar_telefone,
    validar_email,
    atualizar_contatos
)


class TestClientes(unittest.TestCase):

    def setUp(self):

        self.conexao = sqlite3.connect(":memory:")

        self.conexao.row_factory = sqlite3.Row

        self.conexao.executescript("""
            CREATE TABLE clientes (
                id_cliente INTEGER PRIMARY KEY,
                nome TEXT,
                telefone TEXT,
                email TEXT,
                contato_verificado INTEGER DEFAULT 0,
                ativo INTEGER DEFAULT 1,
                cobranca_bloqueada INTEGER DEFAULT 0
            );

            INSERT INTO clientes (
                id_cliente,
                nome
            )
            VALUES (1, 'Cliente Teste');
        """)

    def tearDown(self):

        self.conexao.close()

    def test_consultar_clientes(self):

        clientes = consultar_clientes(
            self.conexao
        )

        self.assertEqual(len(clientes), 1)

    def test_telefone_valido(self):

        resultado = normalizar_telefone(
            "(21) 90000-0000"
        )

        self.assertEqual(
            resultado,
            "+5521900000000"
        )

    def test_telefone_internacional(self):

        resultado = normalizar_telefone(
            "+55 (21) 90000-0000"
        )

        self.assertEqual(
            resultado,
            "+5521900000000"
        )

    def test_telefone_invalido(self):

        with self.assertRaises(ValueError):

            normalizar_telefone("123")

    def test_telefone_vazio(self):

        self.assertIsNone(
            normalizar_telefone("")
        )

    def test_email_valido(self):

        self.assertEqual(
            validar_email("cliente@example.com"),
            "cliente@example.com"
        )

    def test_email_invalido(self):

        with self.assertRaises(ValueError):

            validar_email("email_invalido")

    def test_email_vazio(self):

        self.assertIsNone(
            validar_email("")
        )

    def test_atualizar_contatos(self):

        atualizar_contatos(
            self.conexao,
            1,
            "(21) 90000-0000",
            "cliente@example.com",
            False
        )

        cliente = consultar_clientes(
            self.conexao
        )[0]

        self.assertEqual(
            cliente["telefone"],
            "+5521900000000"
        )

        self.assertEqual(
            cliente["email"],
            "cliente@example.com"
        )

        self.assertEqual(
            cliente["contato_verificado"],
            0
        )

    def test_verificar_contato(self):

        atualizar_contatos(
            self.conexao,
            1,
            "",
            "cliente@example.com",
            True
        )

        cliente = consultar_clientes(
            self.conexao
        )[0]

        self.assertEqual(
            cliente["contato_verificado"],
            1
        )

    def test_verificar_sem_contato(self):

        with self.assertRaises(ValueError):

            atualizar_contatos(
                self.conexao,
                1,
                "",
                "",
                True
            )

    def test_cliente_inexistente(self):

        with self.assertRaises(ValueError):

            atualizar_contatos(
                self.conexao,
                999,
                "",
                "cliente@example.com",
                False
            )


if __name__ == "__main__":

    unittest.main()
