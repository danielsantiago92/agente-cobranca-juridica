from unittest.mock import patch
import unittest
import sqlite3

from canais import alterar_canal
from auditoria import criar_tabela_auditoria


class TestCanais(unittest.TestCase):

    def setUp(self):

        seguranca = patch(
            "canais.exigir_seguranca_operacional",
            return_value=None
        )
        seguranca.start()
        self.addCleanup(seguranca.stop)

        self.conexao = sqlite3.connect(":memory:")

        self.conexao.row_factory = sqlite3.Row

        self.conexao.execute(
            "PRAGMA foreign_keys = ON"
        )

        self.conexao.executescript("""
            CREATE TABLE cobrancas (

                id_cobranca INTEGER PRIMARY KEY,

                canal TEXT,

                status TEXT

            );

            INSERT INTO cobrancas VALUES
                (1, 'WHATSAPP', 'PENDENTE'),
                (2, 'WHATSAPP', 'APROVADA'),
                (3, 'EMAIL', 'ENVIADA'),
                (4, 'EMAIL', 'CANCELADA'),
                (5, 'WHATSAPP', 'BLOQUEADA');
        """)

        criar_tabela_auditoria(self.conexao)

        self.conexao.commit()

    def tearDown(self):

        self.conexao.close()

    def consultar_canal(self, id_cobranca):

        registro = self.conexao.execute("""
            SELECT canal
            FROM cobrancas
            WHERE id_cobranca = ?
        """, (id_cobranca,)).fetchone()

        return registro["canal"]

    def test_alterar_para_email(self):

        resultado = alterar_canal(
            self.conexao,
            1,
            "EMAIL",
            "Administrador Teste"
        )

        self.assertEqual(
            resultado,
            "Canal alterado com sucesso!"
        )

        self.assertEqual(
            self.consultar_canal(1),
            "EMAIL"
        )

    def test_alterar_para_whatsapp(self):

        alterar_canal(
            self.conexao,
            1,
            "EMAIL",
            "Administrador Teste"
        )

        alterar_canal(
            self.conexao,
            1,
            "WHATSAPP",
            "Administrador Teste"
        )

        self.assertEqual(
            self.consultar_canal(1),
            "WHATSAPP"
        )

    def test_cobranca_aprovada(self):

        resultado = alterar_canal(
            self.conexao,
            2,
            "EMAIL",
            "Administrador Teste"
        )

        self.assertIn(
            "Somente cobranças pendentes",
            resultado
        )

        self.assertEqual(
            self.consultar_canal(2),
            "WHATSAPP"
        )

    def test_cobranca_enviada(self):

        resultado = alterar_canal(
            self.conexao,
            3,
            "WHATSAPP",
            "Administrador Teste"
        )

        self.assertIn(
            "Somente cobranças pendentes",
            resultado
        )

    def test_cobranca_cancelada(self):

        resultado = alterar_canal(
            self.conexao,
            4,
            "WHATSAPP",
            "Administrador Teste"
        )

        self.assertIn(
            "Somente cobranças pendentes",
            resultado
        )

    def test_cobranca_bloqueada(self):

        resultado = alterar_canal(
            self.conexao,
            5,
            "EMAIL",
            "Administrador Teste"
        )

        self.assertIn(
            "Somente cobranças pendentes",
            resultado
        )

    def test_canal_invalido(self):

        with self.assertRaises(ValueError):

            alterar_canal(
                self.conexao,
                1,
                "SMS",
                "Administrador Teste"
            )

    def test_responsavel_vazio(self):

        with self.assertRaises(ValueError):

            alterar_canal(
                self.conexao,
                1,
                "EMAIL",
                ""
            )

    def test_cobranca_inexistente(self):

        resultado = alterar_canal(
            self.conexao,
            999,
            "EMAIL",
            "Administrador Teste"
        )

        self.assertEqual(
            resultado,
            "Cobrança não encontrada."
        )

    def test_registro_auditoria(self):

        alterar_canal(
            self.conexao,
            1,
            "EMAIL",
            "Administrador Teste"
        )

        evento = self.conexao.execute("""
            SELECT *
            FROM auditoria
        """).fetchone()

        self.assertEqual(
            evento["evento"],
            "REVISAO"
        )

        self.assertIn(
            "WHATSAPP para EMAIL",
            evento["detalhes"]
        )


if __name__ == "__main__":

    unittest.main()
