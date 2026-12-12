
import unittest
import sqlite3

from unittest.mock import patch

from auditoria import criar_tabela_auditoria

from comunicacao_manual import registrar_simulacao


class TestComunicacaoManual(unittest.TestCase):

    def setUp(self):

        seguranca = patch(
            "comunicacao_manual.exigir_seguranca_operacional",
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

                status TEXT,

                data_envio TEXT

            );

            INSERT INTO cobrancas

            VALUES (1, 'APROVADA', NULL);
        """)

        criar_tabela_auditoria(self.conexao)

        self.conexao.commit()

        self.cobranca = {

            "id_cobranca": 1,

            "comunicacao_permitida": True,

            "motivo_comunicacao": "Permitida."

        }

    def tearDown(self):

        self.conexao.close()

    def consultar_eventos(self):

        return self.conexao.execute("""
            SELECT *
            FROM auditoria
            ORDER BY id_auditoria
        """).fetchall()

    @patch("comunicacao_manual.preparar_comunicacoes")
    def test_simulacao_permitida(self, mock):

        mock.return_value = [self.cobranca]

        resultado = registrar_simulacao(
            self.conexao,
            1,
            "Administrador Teste"
        )

        self.assertEqual(
            resultado,
            "Simulação registrada com sucesso!"
        )

        eventos = self.consultar_eventos()

        self.assertEqual(len(eventos), 1)

        self.assertEqual(
            eventos[0]["evento"],
            "SIMULACAO"
        )

    @patch("comunicacao_manual.preparar_comunicacoes")
    def test_simulacao_bloqueada(self, mock):

        self.cobranca["comunicacao_permitida"] = False

        self.cobranca["motivo_comunicacao"] = (
            "Telefone não cadastrado."
        )

        mock.return_value = [self.cobranca]

        resultado = registrar_simulacao(
            self.conexao,
            1,
            "Administrador Teste"
        )

        self.assertIn(
            "Comunicação bloqueada",
            resultado
        )

        eventos = self.consultar_eventos()

        self.assertEqual(
            eventos[0]["evento"],
            "BLOQUEIO"
        )

        self.assertIn(
            "Telefone não cadastrado.",
            eventos[0]["detalhes"]
        )

    @patch("comunicacao_manual.preparar_comunicacoes")
    def test_cobranca_inexistente(self, mock):

        mock.return_value = []

        resultado = registrar_simulacao(
            self.conexao,
            999,
            "Administrador Teste"
        )

        self.assertEqual(
            resultado,
            "Cobrança aprovada não encontrada."
        )

        self.assertEqual(
            len(self.consultar_eventos()),
            0
        )

    def test_responsavel_vazio(self):

        with self.assertRaises(ValueError):

            registrar_simulacao(
                self.conexao,
                1,
                ""
            )

    @patch("comunicacao_manual.preparar_comunicacoes")
    def test_registrar_responsavel(self, mock):

        mock.return_value = [self.cobranca]

        registrar_simulacao(
            self.conexao,
            1,
            "Administrador Teste"
        )

        evento = self.consultar_eventos()[0]

        self.assertEqual(
            evento["responsavel"],
            "Administrador Teste"
        )

    @patch("comunicacao_manual.preparar_comunicacoes")
    def test_preservar_status(self, mock):

        mock.return_value = [self.cobranca]

        registrar_simulacao(
            self.conexao,
            1,
            "Administrador Teste"
        )

        cobranca = self.conexao.execute("""
            SELECT status
            FROM cobrancas
            WHERE id_cobranca = 1
        """).fetchone()

        self.assertEqual(
            cobranca["status"],
            "APROVADA"
        )

    @patch("comunicacao_manual.preparar_comunicacoes")
    def test_nao_registrar_envio(self, mock):

        mock.return_value = [self.cobranca]

        registrar_simulacao(
            self.conexao,
            1,
            "Administrador Teste"
        )

        cobranca = self.conexao.execute("""
            SELECT data_envio
            FROM cobrancas
            WHERE id_cobranca = 1
        """).fetchone()

        self.assertIsNone(
            cobranca["data_envio"]
        )

    @patch("comunicacao_manual.preparar_comunicacoes")
    def test_rollback(self, mock):

        mock.return_value = [self.cobranca]

        registrar_simulacao(
            self.conexao,
            1,
            "Administrador Teste"
        )

        self.conexao.rollback()

        self.assertEqual(
            len(self.consultar_eventos()),
            0
        )


if __name__ == "__main__":

    unittest.main()
