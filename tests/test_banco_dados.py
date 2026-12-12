import sqlite3
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from banco_dados import (
    conectar_banco_existente,
    configurar_conexao
)


from banco_dados import (
    conectar_banco_existente,
    configurar_conexao,
    _reservar_arquivo_banco
)


class TestBancoDados(unittest.TestCase):

    def setUp(self):

        temporario = TemporaryDirectory()

        self.addCleanup(
            temporario.cleanup
        )

        self.raiz = Path(
            temporario.name
        )

        self.banco = (
            self.raiz
            / "dados"
            / "escritorio.db"
        )

        caminho = patch(
            "banco_dados.CAMINHO_BANCO",
            self.banco
        )

        caminho.start()

        self.addCleanup(
            caminho.stop
        )

    def preparar_banco(self):

        self.banco.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        conexao = sqlite3.connect(
            self.banco
        )

        try:

            conexao.execute("""
                CREATE TABLE clientes (
                    id INTEGER PRIMARY KEY,
                    nome TEXT NOT NULL
                )
            """)

            conexao.execute("""
                INSERT INTO clientes (nome)
                VALUES ('Cliente ficticio')
            """)

            conexao.commit()

        finally:

            conexao.close()

    def abrir_conexao(self):

        conexao = conectar_banco_existente()

        self.addCleanup(
            conexao.close
        )

        return conexao

    def test_banco_existente(self):

        self.preparar_banco()

        conexao = self.abrir_conexao()

        self.assertIsInstance(
            conexao,
            sqlite3.Connection
        )

    def test_banco_ausente(self):

        self.banco.parent.mkdir()

        with self.assertRaises(
            sqlite3.OperationalError
        ):

            conectar_banco_existente()

        self.assertFalse(
            self.banco.exists()
        )

    def test_diretorio_ausente(self):

        with self.assertRaises(
            sqlite3.OperationalError
        ):

            conectar_banco_existente()

        self.assertFalse(
            self.banco.parent.exists()
        )

    def test_preservar_registros(self):

        self.preparar_banco()

        conexao = self.abrir_conexao()

        registro = conexao.execute("""
            SELECT nome FROM clientes
        """).fetchone()

        self.assertEqual(
            registro["nome"],
            "Cliente ficticio"
        )

    def test_row_factory(self):

        self.preparar_banco()

        conexao = self.abrir_conexao()

        self.assertIs(
            conexao.row_factory,
            sqlite3.Row
        )

    def test_chaves_estrangeiras(self):

        self.preparar_banco()

        conexao = self.abrir_conexao()

        resultado = conexao.execute(
            "PRAGMA foreign_keys"
        ).fetchone()

        self.assertEqual(
            resultado[0],
            1
        )

    def test_permitir_escrita(self):

        self.preparar_banco()

        conexao = self.abrir_conexao()

        conexao.execute("""
            INSERT INTO clientes (nome)
            VALUES ('Segundo cliente')
        """)

        conexao.commit()

        total = conexao.execute("""
            SELECT COUNT(*) FROM clientes
        """).fetchone()[0]

        self.assertEqual(
            total,
            2
        )

    def test_preservar_arquivo_original(self):

        self.preparar_banco()

        antes = self.banco.read_bytes()

        conexao = conectar_banco_existente()

        conexao.close()

        depois = self.banco.read_bytes()

        self.assertEqual(
            antes,
            depois
        )

    def test_caminho_com_espacos_e_acentos(self):

        self.banco = (
            self.raiz
            / "Área de Testes"
            / "escritório.db"
        )

        with patch(
            "banco_dados.CAMINHO_BANCO",
            self.banco
        ):

            self.preparar_banco()

            conexao = self.abrir_conexao()

            total = conexao.execute("""
                SELECT COUNT(*) FROM clientes
            """).fetchone()[0]

            self.assertEqual(
                total,
                1
            )

    def test_diretorio_no_lugar_do_banco(self):

        self.banco.mkdir(
            parents=True
        )

        with self.assertRaises(
            sqlite3.OperationalError
        ):

            conectar_banco_existente()

        self.assertTrue(
            self.banco.is_dir()
        )

    def test_configurar_conexao(self):

        conexao = sqlite3.connect(
            ":memory:"
        )

        self.addCleanup(
            conexao.close
        )

        resultado = configurar_conexao(
            conexao
        )

        self.assertIs(
            resultado,
            conexao
        )

        self.assertIs(
            resultado.row_factory,
            sqlite3.Row
        )

    def test_falha_configuracao_fecha_conexao(self):

        from unittest.mock import Mock

        conexao = Mock()

        conexao.execute.side_effect = (
            sqlite3.OperationalError(
                "Falha simulada"
            )
        )

        with self.assertRaises(
            sqlite3.OperationalError
        ):

            configurar_conexao(conexao)

        conexao.close.assert_called_once()

    
    def test_reservar_banco_ausente(self):

        resultado = _reservar_arquivo_banco()

        self.assertEqual(
            resultado,
            self.banco
        )

        self.assertTrue(
            self.banco.is_file()
        )

    def test_reservar_arquivo_vazio(self):

        _reservar_arquivo_banco()

        self.assertEqual(
            self.banco.stat().st_size,
            0
        )

    def test_reserva_duplicada_bloqueada(self):

        _reservar_arquivo_banco()

        with self.assertRaises(FileExistsError):

            _reservar_arquivo_banco()

    def test_reserva_preserva_banco_existente(self):

        self.preparar_banco()

        antes = self.banco.read_bytes()

        with self.assertRaises(FileExistsError):

            _reservar_arquivo_banco()

        self.assertEqual(
            antes,
            self.banco.read_bytes()
        )

    def test_reserva_permite_criar_tabela(self):

        _reservar_arquivo_banco()

        conexao = self.abrir_conexao()

        conexao.execute("""
            CREATE TABLE teste (
                id INTEGER PRIMARY KEY
            )
        """)

        conexao.commit()

        resultado = conexao.execute("""
            SELECT name
            FROM sqlite_master
            WHERE name = 'teste'
        """).fetchone()

        self.assertEqual(
            resultado["name"],
            "teste"
        )

    def test_reserva_falha_de_acesso(self):

        with patch.object(
            Path,
            "open",
            side_effect=PermissionError(
                "Acesso negado."
            )
        ):

            with self.assertRaises(PermissionError):

                _reservar_arquivo_banco()

        self.assertFalse(
            self.banco.exists()
        )


if __name__ == "__main__":

    unittest.main()