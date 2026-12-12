import sqlite3
import unittest

from unittest.mock import patch

from criptografia import gerar_chave

from persistencia_protegida import (
    consultar_versao_criptografia,
    preparar_gravacao,
    preparar_leitura
)


class TestPersistenciaProtegida(unittest.TestCase):

    def setUp(self):

        self.conexao = sqlite3.connect(":memory:")
        self.conexao.row_factory = sqlite3.Row

        self.addCleanup(self.conexao.close)

        self.chave = gerar_chave()

        self.registro = {
            "nome": "Cliente Teste",
            "telefone": "+5521999991234",
            "email": "teste@example.com",
            "mensagem": "Mensagem de teste"
        }

        for modulo in (
            "dados_protegidos",
            "persistencia_protegida"
        ):

            mock = patch(
                f"{modulo}.carregar_chave_mestra",
                return_value=self.chave
            )

            mock.start()
            self.addCleanup(mock.stop)

    def ativar_criptografia(self):

        self.conexao.execute("""
            CREATE TABLE seguranca_dados (
                id INTEGER PRIMARY KEY,
                versao INTEGER NOT NULL
            )
        """)

        self.conexao.execute("""
            INSERT INTO seguranca_dados
            VALUES (1, 1)
        """)

    def test_banco_legado(self):

        self.assertEqual(
            consultar_versao_criptografia(
                self.conexao
            ),
            0
        )

        self.assertEqual(
            preparar_gravacao(
                self.conexao,
                self.registro
            ),
            self.registro
        )

    def test_banco_protegido(self):

        self.ativar_criptografia()

        protegido = preparar_gravacao(
            self.conexao,
            self.registro
        )

        for campo in self.registro:

            self.assertNotEqual(
                protegido[campo],
                self.registro[campo]
            )

        recuperado = preparar_leitura(
            self.conexao,
            [protegido]
        )

        self.assertEqual(
            recuperado[0],
            self.registro
        )

    def test_armazenamento_sqlite(self):

        self.ativar_criptografia()

        self.conexao.execute("""
            CREATE TABLE clientes (
                nome TEXT,
                telefone TEXT,
                email TEXT
            )
        """)

        protegido = preparar_gravacao(
            self.conexao,
            self.registro
        )

        self.conexao.execute("""
            INSERT INTO clientes
            VALUES (?, ?, ?)
        """, (
            protegido["nome"],
            protegido["telefone"],
            protegido["email"]
        ))

        registros = self.conexao.execute("""
            SELECT * FROM clientes
        """).fetchall()

        for campo in (
            "nome",
            "telefone",
            "email"
        ):

            self.assertNotEqual(
                registros[0][campo],
                self.registro[campo]
            )

        recuperados = preparar_leitura(
            self.conexao,
            registros
        )

        for campo in (
            "nome",
            "telefone",
            "email"
        ):

            self.assertEqual(
                recuperados[0][campo],
                self.registro[campo]
            )

    def test_versao_desconhecida(self):

        self.ativar_criptografia()

        self.conexao.execute("""
            UPDATE seguranca_dados
            SET versao = 99
        """)

        with self.assertRaises(RuntimeError):

            preparar_gravacao(
                self.conexao,
                self.registro
            )

    def test_registro_seguranca_ausente(self):

        self.ativar_criptografia()

        self.conexao.execute("""
            DELETE FROM seguranca_dados
        """)

        with self.assertRaises(RuntimeError):

            consultar_versao_criptografia(
                self.conexao
            )

    def test_rejeitar_dados_sem_criptografia(self):

        self.ativar_criptografia()

        with self.assertRaises(ValueError):

            preparar_leitura(
                self.conexao,
                [self.registro]
            )

    def test_dados_adulterados(self):

        self.ativar_criptografia()

        protegido = preparar_gravacao(
            self.conexao,
            self.registro
        )

        protegido["nome"] = "CONTEUDO_ADULTERADO"

        with self.assertRaises(ValueError):

            preparar_leitura(
                self.conexao,
                [protegido]
            )


if __name__ == "__main__":

    unittest.main()

    