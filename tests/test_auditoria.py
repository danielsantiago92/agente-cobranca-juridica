
import unittest
import sqlite3

from auditoria import (
    criar_tabela_auditoria,
    registrar_evento,
    consultar_auditoria
)


class TestAuditoria(unittest.TestCase):

    def setUp(self):

        self.conexao = sqlite3.connect(":memory:")

        self.conexao.row_factory = sqlite3.Row

        self.conexao.execute(
            "PRAGMA foreign_keys = ON"
        )

        self.conexao.executescript("""
            CREATE TABLE clientes (
                id_cliente INTEGER PRIMARY KEY,
                nome TEXT
            );

            CREATE TABLE contratos (
                id_contrato INTEGER PRIMARY KEY,
                id_cliente INTEGER
            );

            CREATE TABLE parcelas (
                id_parcela INTEGER PRIMARY KEY,
                id_contrato INTEGER
            );

            CREATE TABLE cobrancas (
                id_cobranca INTEGER PRIMARY KEY,
                id_parcela INTEGER
            );

            INSERT INTO clientes
            VALUES (1, 'Cliente Teste');

            INSERT INTO contratos
            VALUES (1, 1);

            INSERT INTO parcelas
            VALUES (1, 1);

            INSERT INTO cobrancas
            VALUES (1, 1);
        """)

        criar_tabela_auditoria(self.conexao)

        self.conexao.commit()

    def tearDown(self):

        self.conexao.close()

    def test_criar_tabela(self):

        tabela = self.conexao.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'auditoria'
        """).fetchone()

        self.assertIsNotNone(tabela)

    def test_auditoria_vazia(self):

        registros = consultar_auditoria(
            self.conexao
        )

        self.assertEqual(len(registros), 0)

    def test_registrar_aprovacao(self):

        registrar_evento(
            self.conexao,
            1,
            "APROVACAO",
            "Administrador Teste",
            "Cobrança aprovada."
        )

        registros = consultar_auditoria(
            self.conexao
        )

        self.assertEqual(len(registros), 1)

        self.assertEqual(
            registros[0]["evento"],
            "APROVACAO"
        )

    def test_registrar_cancelamento(self):

        registrar_evento(
            self.conexao,
            1,
            "CANCELAMENTO",
            "Administrador Teste",
            "Contrato em revisão."
        )

        registro = consultar_auditoria(
            self.conexao
        )[0]

        self.assertEqual(
            registro["evento"],
            "CANCELAMENTO"
        )

    def test_registrar_bloqueio(self):

        registrar_evento(
            self.conexao,
            1,
            "BLOQUEIO",
            "Administrador Teste",
            "Pagamento pendente."
        )

        registro = consultar_auditoria(
            self.conexao
        )[0]

        self.assertEqual(
            registro["evento"],
            "BLOQUEIO"
        )

    def test_evento_invalido(self):

        with self.assertRaises(ValueError):

            registrar_evento(
                self.conexao,
                1,
                "EVENTO_INVALIDO",
                "Administrador Teste"
            )

    def test_responsavel_vazio(self):

        with self.assertRaises(ValueError):

            registrar_evento(
                self.conexao,
                1,
                "APROVACAO",
                ""
            )

    def test_cobranca_inexistente(self):

        with self.assertRaises(
            sqlite3.IntegrityError
        ):

            registrar_evento(
                self.conexao,
                999,
                "APROVACAO",
                "Administrador Teste"
            )

    def test_data_evento(self):

        registrar_evento(
            self.conexao,
            1,
            "REVISAO",
            "Administrador Teste"
        )

        registro = consultar_auditoria(
            self.conexao
        )[0]

        self.assertTrue(
            registro["data_evento"]
        )

    def test_ordem_eventos(self):

        registrar_evento(
            self.conexao,
            1,
            "REVISAO",
            "Administrador Teste"
        )

        registrar_evento(
            self.conexao,
            1,
            "APROVACAO",
            "Administrador Teste"
        )

        registros = consultar_auditoria(
            self.conexao
        )

        self.assertEqual(
            registros[0]["evento"],
            "APROVACAO"
        )

    def test_rollback(self):

        registrar_evento(
            self.conexao,
            1,
            "APROVACAO",
            "Administrador Teste"
        )

        self.conexao.rollback()

        registros = consultar_auditoria(
            self.conexao
        )

        self.assertEqual(len(registros), 0)


if __name__ == "__main__":

    unittest.main()
