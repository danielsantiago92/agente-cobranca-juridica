import sqlite3
import unittest

from criptografia import gerar_chave
from criar_tabelas import criar_estrutura
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from migrar_banco import gerar_banco_candidato

from migrar_banco import (
    migrar_campos,
    validar_campos,
    validar_registros_completos,
    validar_estrutura_completa
)

from persistencia_protegida import (
    consultar_versao_criptografia
)


class TestMigrarBanco(unittest.TestCase):

    def setUp(self):

        self.chave = gerar_chave()

        self.origem = sqlite3.connect(":memory:")
        self.destino = sqlite3.connect(":memory:")

        self.addCleanup(self.origem.close)
        self.addCleanup(self.destino.close)

        self.origem.row_factory = sqlite3.Row
        self.destino.row_factory = sqlite3.Row

        criar_estrutura(self.origem)

        self.origem.execute("""
            INSERT INTO clientes (
                nome, telefone, email
            )
            VALUES (?, ?, ?)
        """, (
            "Cliente Teste",
            "21999999999",
            "teste@example.com"
        ))

        self.origem.commit()

        self.origem.backup(self.destino)

    def migrar(self):

        return migrar_campos(
            self.destino,
            self.chave
        )

    def test_migracao_completa(self):

        resultado = self.migrar()

        self.assertEqual(resultado["clientes"], 1)

        self.assertEqual(
            consultar_versao_criptografia(self.destino),
            1
        )

        self.assertTrue(
            validar_campos(
                self.origem,
                self.destino,
                self.chave
            )
        )

    def test_origem_preservada(self):

        self.migrar()

        registro = self.origem.execute("""
            SELECT nome FROM clientes
        """).fetchone()

        self.assertEqual(
            registro["nome"],
            "Cliente Teste"
        )

        self.assertEqual(
            consultar_versao_criptografia(self.origem),
            0
        )

    def test_dados_criptografados(self):

        self.migrar()

        registro = self.destino.execute("""
            SELECT nome, telefone, email
            FROM clientes
        """).fetchone()

        self.assertNotEqual(
            registro["nome"],
            "Cliente Teste"
        )

        self.assertNotEqual(
            registro["telefone"],
            "21999999999"
        )

        self.assertNotEqual(
            registro["email"],
            "teste@example.com"
        )

    def test_migracao_duplicada(self):

        self.migrar()

        with self.assertRaises(RuntimeError):

            self.migrar()

    def test_chave_incorreta(self):

        self.migrar()

        with self.assertRaises(ValueError):

            validar_campos(
                self.origem,
                self.destino,
                gerar_chave()
            )

    def test_dados_adulterados(self):

        self.migrar()

        self.destino.execute("""
            UPDATE clientes
            SET nome = 'INVALIDO'
        """)

        with self.assertRaises(ValueError):

            validar_campos(
                self.origem,
                self.destino,
                self.chave
            )

    def test_registros_completos(self):

        self.migrar()

        self.assertGreater(
            validar_registros_completos(
                self.origem,
                self.destino,
                self.chave
            ),
            0
        )

    def test_registro_alterado(self):

        self.migrar()

        self.destino.execute("""
            UPDATE clientes
            SET ativo = 0
        """)

        with self.assertRaises(RuntimeError):

            validar_registros_completos(
                self.origem,
                self.destino,
                self.chave
            )

    def test_registro_excluido(self):

        self.migrar()

        self.destino.execute("""
            DELETE FROM clientes
        """)

        with self.assertRaises(RuntimeError):

            validar_registros_completos(
                self.origem,
                self.destino,
                self.chave
            )

    def test_estrutura_preservada(self):

        self.migrar()

        self.assertGreater(
            validar_estrutura_completa(
                self.origem,
                self.destino
            ),
            0
        )

    def test_estrutura_alterada(self):

        self.migrar()

        self.destino.execute("""
            CREATE TABLE tabela_indevida (
                id INTEGER PRIMARY KEY
            )
        """)

        with self.assertRaises(RuntimeError):

            validar_estrutura_completa(
                self.origem,
                self.destino
            )

    def gerar_candidato_teste(self, pasta):

        with patch.dict(
            "os.environ",
            {"LOCALAPPDATA": pasta}
        ), patch(
            "migrar_banco.validar_banco"
        ), patch(
            "migrar_banco.analisar_financeiro",
            return_value=[]
        ):

            return gerar_banco_candidato(
                self.origem,
                self.destino,
                self.chave
            )

    def test_geracao_arquivo_fisico(self):

        self.migrar()
        self.destino.commit()

        with TemporaryDirectory() as pasta:

            caminho = self.gerar_candidato_teste(pasta)

            self.assertTrue(caminho.is_file())
            self.assertGreater(caminho.stat().st_size, 0)

            conexao = sqlite3.connect(caminho)

            try:

                conexao.row_factory = sqlite3.Row

                self.assertEqual(
                    consultar_versao_criptografia(conexao),
                    1
                )

                self.assertTrue(
                    validar_campos(
                        self.origem,
                        conexao,
                        self.chave
                    )
                )

                self.assertEqual(
                    conexao.execute(
                        "PRAGMA integrity_check"
                    ).fetchone()[0],
                    "ok"
                )

            finally:

                conexao.close()

    def test_arquivo_sem_nome_em_texto_aberto(self):

        self.migrar()
        self.destino.commit()

        with TemporaryDirectory() as pasta:

            caminho = self.gerar_candidato_teste(pasta)

            conteudo = caminho.read_bytes()

            self.assertNotIn(
                b"Cliente Teste",
                conteudo
            )

            self.assertNotIn(
                b"teste@example.com",
                conteudo
            )

            self.assertNotIn(
                b"21999999999",
                conteudo
            )

    def test_falha_validacao_nao_publica_arquivo(self):

        self.migrar()

        self.destino.execute("""
            UPDATE clientes
            SET ativo = 0
        """)

        self.destino.commit()

        with TemporaryDirectory() as pasta:

            with self.assertRaises(RuntimeError):

                self.gerar_candidato_teste(pasta)

            arquivos = list(
                Path(pasta).rglob("*.db")
            )

            self.assertEqual(arquivos, [])


if __name__ == "__main__":

    unittest.main()

    