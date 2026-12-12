import sqlite3
import unittest
import tempfile

from pathlib import Path
from contextlib import closing
from unittest.mock import patch

from criptografia import gerar_chave
from proteger_backup import (
    proteger_backup,
    recuperar_backup_protegido
)
from cryptography.fernet import Fernet, InvalidToken

import restaurar_backup as restauracao


class TestRestaurarBackup(unittest.TestCase):

    def setUp(self):

        self.temporario = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporario.cleanup)

        self.pasta = Path(self.temporario.name)
        self.backups = self.pasta / "backups"
        self.recuperacao = self.pasta / "recuperacao"

        self.backups.mkdir()
        self.recuperacao.mkdir()

        self.arquivo = self.backups / "escritorio_teste.db"
        self.chave = gerar_chave()

        configuracoes = [
            patch.object(
                restauracao,
                "PASTA_BACKUPS",
                self.backups
            ),
            patch.object(
                restauracao,
                "PASTA_RECUPERACAO",
                self.recuperacao
            ),
            patch(
                "proteger_backup.carregar_chave_mestra",
                return_value=self.chave
            ),
            patch(
                "registro_instalacao.consultar_versao_obrigatoria",
                return_value=1
            )
        ]

        for configuracao in configuracoes:
            configuracao.start()
            self.addCleanup(configuracao.stop)

        self.criar_banco_teste()

    def criar_banco_teste(self):

        with closing(sqlite3.connect(self.arquivo)) as conexao:

            for tabela in restauracao.TABELAS_OBRIGATORIAS:

                conexao.execute(f"""
                    CREATE TABLE {tabela} (
                        id INTEGER PRIMARY KEY,
                        descricao TEXT
                    )
                """)

            conexao.execute("""
                INSERT INTO clientes (descricao)
                VALUES (?)
            """, ("Cliente Teste",))

            conexao.commit()

    def criar_backup_protegido(self):

        with closing(sqlite3.connect(self.arquivo)) as conexao:

            conexao.execute("""
                CREATE TABLE seguranca_dados (
                    id INTEGER PRIMARY KEY,
                    versao INTEGER NOT NULL
                )
            """)

            conexao.execute("""
                INSERT INTO seguranca_dados
                VALUES (1, 1)
            """)

            conexao.commit()

        return proteger_backup(self.arquivo)

    def criar_backup_invalido(self, dados):

        arquivo = self.backups / "escritorio_invalido.enc"

        arquivo.write_bytes(
            Fernet(self.chave).encrypt(dados)
        )

        return arquivo

    def inventario_arquivos(self):

        return {
            arquivo.relative_to(self.pasta)
            for arquivo in self.pasta.rglob("*")
        }

    def test_listar_backups(self):

        protegido = self.criar_backup_protegido()
        arquivos = restauracao.listar_backups()

        self.assertIn(protegido, arquivos)
        self.assertNotIn(self.arquivo, arquivos)

    def test_restaurar_backup(self):

        arquivo = self.criar_backup_protegido()
        resumo = restauracao.restaurar_backup(arquivo)

        self.assertEqual(resumo["clientes"], 1)
        self.assertEqual(resumo["contratos"], 0)

    def test_preservar_backup_original(self):

        arquivo = self.criar_backup_protegido()
        original = arquivo.read_bytes()

        restauracao.restaurar_backup(arquivo)

        self.assertEqual(arquivo.read_bytes(), original)

    def test_preservar_registros(self):

        arquivo = self.criar_backup_protegido()

        restauracao.restaurar_backup(arquivo)

        dados = recuperar_backup_protegido(arquivo)

        with closing(sqlite3.connect(":memory:")) as conexao:

            conexao.deserialize(dados)

            registro = conexao.execute("""
                SELECT descricao
                FROM clientes
                WHERE id = 1
            """).fetchone()

            self.assertEqual(registro[0], "Cliente Teste")

    def test_conferir_dados(self):

        resumo = restauracao.conferir_dados(self.arquivo)

        self.assertEqual(resumo["clientes"], 1)
        self.assertEqual(resumo["contratos"], 0)

    def test_backup_inexistente(self):

        arquivo = self.backups / "inexistente.enc"

        with self.assertRaises(FileNotFoundError):
            restauracao.restaurar_backup(arquivo)

    def test_arquivo_fora_da_pasta(self):

        arquivo = self.criar_backup_protegido()

        externo = self.pasta / "externo.enc"
        externo.write_bytes(arquivo.read_bytes())

        with self.assertRaises(ValueError):
            restauracao.restaurar_backup(externo)

    def test_banco_corrompido(self):

        arquivo = self.criar_backup_invalido(
            b"Arquivo que nao e um banco SQLite"
        )

        with self.assertRaises(sqlite3.DatabaseError):
            restauracao.restaurar_backup(arquivo)

    def test_tabela_obrigatoria_ausente(self):

        self.criar_backup_protegido()

        with closing(sqlite3.connect(self.arquivo)) as conexao:

            conexao.execute("DROP TABLE usuarios")
            conexao.commit()

        arquivo = self.criar_backup_invalido(
            self.arquivo.read_bytes()
        )

        with self.assertRaises(RuntimeError):
            restauracao.restaurar_backup(arquivo)

    def test_referencia_invalida(self):

        self.criar_backup_protegido()

        with closing(sqlite3.connect(self.arquivo)) as conexao:

            conexao.execute("PRAGMA foreign_keys = OFF")

            conexao.execute("""
                CREATE TABLE referencias (
                    id INTEGER PRIMARY KEY,
                    id_cliente INTEGER,
                    FOREIGN KEY (id_cliente)
                    REFERENCES clientes(id)
                )
            """)

            conexao.execute("""
                INSERT INTO referencias (id_cliente)
                VALUES (999)
            """)

            conexao.commit()

        arquivo = self.criar_backup_invalido(
            self.arquivo.read_bytes()
        )

        with self.assertRaises(RuntimeError):
            restauracao.restaurar_backup(arquivo)

    def test_recuperacoes_independentes(self):

        arquivo = self.criar_backup_protegido()
        antes = self.inventario_arquivos()

        primeiro = restauracao.restaurar_backup(arquivo)
        segundo = restauracao.restaurar_backup(arquivo)

        self.assertEqual(primeiro, segundo)
        self.assertIsNot(primeiro, segundo)
        self.assertEqual(self.inventario_arquivos(), antes)

    def test_limpar_temporario_em_falha(self):

        arquivo = self.criar_backup_protegido()
        antes = self.inventario_arquivos()

        with patch.object(
            restauracao,
            "validar_banco",
            side_effect=RuntimeError("Falha simulada")
        ):

            with self.assertRaises(RuntimeError):
                restauracao.restaurar_backup(arquivo)

        self.assertEqual(self.inventario_arquivos(), antes)

    def test_recuperacao_em_memoria(self):

        arquivo = self.criar_backup_protegido()

        resumo = restauracao.recuperar_em_memoria(arquivo)

        self.assertEqual(resumo["clientes"], 1)
        self.assertEqual(resumo["contratos"], 0)

    def test_recuperacao_sem_arquivos(self):

        arquivo = self.criar_backup_protegido()
        antes = self.inventario_arquivos()

        restauracao.recuperar_em_memoria(arquivo)

        self.assertEqual(self.inventario_arquivos(), antes)

    def test_recuperacao_original_preservado(self):

        arquivo = self.criar_backup_protegido()
        original = arquivo.read_bytes()

        restauracao.recuperar_em_memoria(arquivo)

        self.assertEqual(arquivo.read_bytes(), original)

    def test_recuperacao_legado_bloqueado(self):

        arquivo = proteger_backup(self.arquivo)

        with self.assertRaises(PermissionError):
            restauracao.recuperar_em_memoria(arquivo)

    def test_recuperacao_sem_criptografia(self):

        with self.assertRaises(ValueError):
            restauracao.recuperar_em_memoria(self.arquivo)

    def test_recuperacao_chave_incorreta(self):

        arquivo = self.criar_backup_protegido()

        with patch(
            "proteger_backup.carregar_chave_mestra",
            return_value=gerar_chave()
        ):

            with self.assertRaises(InvalidToken):
                restauracao.recuperar_em_memoria(arquivo)

    def test_recuperacao_arquivo_adulterado(self):

        arquivo = self.criar_backup_protegido()

        dados = bytearray(arquivo.read_bytes())
        dados[len(dados) // 2] ^= 1

        arquivo.write_bytes(bytes(dados))

        with self.assertRaises(InvalidToken):
            restauracao.recuperar_em_memoria(arquivo)

    def test_recuperacao_controle_ausente(self):

        arquivo = self.criar_backup_protegido()

        with patch(
            "registro_instalacao.consultar_versao_obrigatoria",
            return_value=0
        ):

            with self.assertRaises(PermissionError):
                restauracao.recuperar_em_memoria(arquivo)


if __name__ == "__main__":
    unittest.main()
