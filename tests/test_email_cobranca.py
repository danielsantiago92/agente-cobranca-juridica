
import unittest
import sqlite3

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from email import policy
from email.parser import BytesParser

from auditoria import criar_tabela_auditoria

from email_cobranca import (
    montar_email,
    salvar_email,
    preparar_email_cobranca
)

class TestEmailCobranca(unittest.TestCase):

    def setUp(self):

        seguranca = patch(
            "email_cobranca.exigir_seguranca_operacional",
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

        self.pasta_temporaria = TemporaryDirectory()

        self.pasta = Path(
            self.pasta_temporaria.name
        )

        self.cobranca = {

            "id_cobranca": 1,

            "canal": "EMAIL",

            "email": "cliente@example.com",

            "mensagem": "Olá, Cliente Teste!",

            "comunicacao_permitida": True,

            "motivo_comunicacao": "Permitida."

        }

    def tearDown(self):

        self.conexao.close()

        self.pasta_temporaria.cleanup()

    def consultar_eventos(self):

        return self.conexao.execute("""
            SELECT *
            FROM auditoria
        """).fetchall()

    def test_montar_email(self):

        email = montar_email(
            "cliente@example.com",
            "Mensagem de teste."
        )

        self.assertEqual(
            email["To"],
            "cliente@example.com"
        )

        self.assertEqual(
            email["Subject"],
            "Comunicação administrativa"
        )

        self.assertIn(
            "Mensagem de teste.",
            email.get_content()
        )

    def test_email_invalido(self):

        with self.assertRaises(ValueError):

            montar_email(
                "email-invalido",
                "Mensagem de teste."
            )

    def test_email_vazio(self):

        with self.assertRaises(ValueError):

            montar_email(
                "",
                "Mensagem de teste."
            )

    def test_mensagem_vazia(self):

        with self.assertRaises(ValueError):

            montar_email(
                "cliente@example.com",
                ""
            )

    def test_salvar_email(self):

        email = montar_email(
            "cliente@example.com",
            "Mensagem de teste."
        )

        with patch(
            "email_cobranca.PASTA_EMAILS",
            self.pasta
        ):

            caminho = salvar_email(email, 1)

        self.assertTrue(caminho.exists())

        self.assertEqual(
            caminho.suffix,
            ".eml"
        )

        mensagem_salva = BytesParser(
            policy=policy.default
        ).parsebytes(caminho.read_bytes())

        self.assertEqual(
            mensagem_salva["To"],
            "cliente@example.com"
        )

        self.assertIn(
            "Mensagem de teste.",
            mensagem_salva.get_content()
        )

    @patch("email_cobranca.preparar_comunicacoes")
    def test_canal_nao_autorizado(self, mock):

        self.cobranca["canal"] = "WHATSAPP"

        mock.return_value = [self.cobranca]

        with patch(
            "email_cobranca.PASTA_EMAILS",
            self.pasta
        ):

            resultado = preparar_email_cobranca(
                self.conexao,
                1,
                "Administrador Teste"
            )

        self.assertEqual(
            resultado,
            "Cobrança não autorizada para e-mail."
        )

        eventos = self.consultar_eventos()

        self.assertEqual(
            eventos[0]["evento"],
            "BLOQUEIO"
        )

        self.assertEqual(
            len(list(self.pasta.glob("*.eml"))),
            0
        )

    @patch("email_cobranca.preparar_comunicacoes")
    def test_email_bloqueado(self, mock):

        self.cobranca["comunicacao_permitida"] = False

        self.cobranca["motivo_comunicacao"] = (
            "Pagamento aguardando confirmação"
        )

        mock.return_value = [self.cobranca]

        with patch(
            "email_cobranca.PASTA_EMAILS",
            self.pasta
        ):

            resultado = preparar_email_cobranca(
                self.conexao,
                1,
                "Administrador Teste"
            )

        self.assertIn(
            "E-mail bloqueado",
            resultado
        )

        eventos = self.consultar_eventos()

        self.assertEqual(
            eventos[0]["evento"],
            "BLOQUEIO"
        )

        self.assertEqual(
            len(list(self.pasta.glob("*.eml"))),
            0
        )

    @patch("email_cobranca.preparar_comunicacoes")
    def test_email_autorizado(self, mock):

        mock.return_value = [self.cobranca]

        with patch(
            "email_cobranca.PASTA_EMAILS",
            self.pasta
        ):

            resultado = preparar_email_cobranca(
                self.conexao,
                1,
                "Administrador Teste"
            )

        self.assertIn(
            "Rascunho criado:",
            resultado
        )

        caminho = self.pasta / "cobranca_1.eml"

        self.assertTrue(caminho.exists())

        eventos = self.consultar_eventos()

        self.assertEqual(
            eventos[0]["evento"],
            "SIMULACAO"
        )

        cobranca = self.conexao.execute("""
            SELECT status, data_envio
            FROM cobrancas
            WHERE id_cobranca = 1
        """).fetchone()

        self.assertEqual(
            cobranca["status"],
            "APROVADA"
        )

        self.assertIsNone(
            cobranca["data_envio"]
        )

if __name__ == "__main__":

    unittest.main()

    