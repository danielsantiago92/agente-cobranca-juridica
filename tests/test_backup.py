
import os
import sqlite3
import unittest
import tempfile

from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from contextlib import closing
from criptografia import gerar_chave
from proteger_backup import recuperar_backup_protegido

import backup

class TestBackup(unittest.TestCase):

    def setUp(self):

        self.temporario = tempfile.TemporaryDirectory()

        self.addCleanup(self.temporario.cleanup)

        self.pasta = Path(self.temporario.name)

        self.banco = self.pasta / "teste.db"

        self.backups = self.pasta / "backups"

        self.backups.mkdir()

        self.chave = gerar_chave()

        configuracoes = [

            patch(
                "restaurar_backup.PASTA_BACKUPS",
                self.backups
            ),
            patch(
                "proteger_backup.carregar_chave_mestra",
                return_value=self.chave
            ),
            patch(
                "registro_instalacao.consultar_versao_obrigatoria",
                return_value=1
            ),
            patch(
                "controle_inicializacao.bloqueio_inicializacao_existe",
                return_value=False
            )
        ]

        for configuracao in configuracoes:

            configuracao.start()

            self.addCleanup(configuracao.stop)

        conexao = sqlite3.connect(self.banco)

        try:

            conexao.execute("""
                CREATE TABLE clientes (
                    id INTEGER PRIMARY KEY,
                    nome TEXT NOT NULL
                )
            """)

            conexao.execute("""
                INSERT INTO clientes (nome)
                VALUES (?)
            """, ("Cliente Teste",))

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

            for tabela in (
                "contratos",
                "parcelas",
                "pagamentos",
                "cobrancas",
                "usuarios"
            ):

              conexao.execute(f"""
                    CREATE TABLE {tabela} (
                        id INTEGER PRIMARY KEY
                    )
                """)

            conexao.commit()

        finally:

            conexao.close()

        patch_banco = patch.object(
            backup,
            "CAMINHO_BANCO",
            self.banco
        )

        patch_pasta = patch.object(
            backup,
            "PASTA_BACKUPS",
            self.backups
        )

        patch_banco.start()

        self.addCleanup(patch_banco.stop)

        patch_pasta.start()

        self.addCleanup(patch_pasta.stop)

    def test_criar_backup(self):

        arquivo = backup.criar_backup()

        self.assertTrue(arquivo.exists())

        self.assertEqual(arquivo.suffix, ".enc")

    def test_integridade_backup(self):

        arquivo = backup.criar_backup()

        dados = recuperar_backup_protegido(arquivo)

        with closing(
            sqlite3.connect(":memory:")
        ) as conexao:

            conexao.deserialize(dados)

            self.assertTrue(
                backup.verificar_integridade(conexao)
            )


    def test_preservar_dados(self):

        arquivo = backup.criar_backup()

        dados = recuperar_backup_protegido(arquivo)

        with closing(
            sqlite3.connect(":memory:")
        ) as conexao:

            conexao.deserialize(dados)

            registro = conexao.execute("""
                SELECT nome FROM clientes
                WHERE id = 1
            """).fetchone()

            self.assertEqual(
                registro[0],
                "Cliente Teste"
            )


    def test_banco_inexistente(self):

        self.banco.unlink()

        with self.assertRaises(FileNotFoundError):

            backup.criar_backup()

    def test_backups_independentes(self):

        primeiro = backup.criar_backup()

        segundo = backup.criar_backup()

        self.assertNotEqual(primeiro, segundo)

        self.assertTrue(primeiro.exists())

        self.assertTrue(segundo.exists())

    def test_remover_backup_antigo(self):

        antigo = backup.criar_backup()

        recente = backup.criar_backup()

        passado = (
            datetime.now(timezone.utc)
            - timedelta(days=31)
        ).timestamp()

        os.utime(antigo, (passado, passado))

        removidos = backup.limpar_backups_antigos()

        self.assertEqual(removidos, 1)

        self.assertFalse(antigo.exists())

        self.assertTrue(recente.exists())

    def test_preservar_backup_recente(self):

        arquivo = backup.criar_backup()

        removidos = backup.limpar_backups_antigos()

        self.assertEqual(removidos, 0)

        self.assertTrue(arquivo.exists())

    def test_preservar_ultimo_backup(self):

        arquivo = backup.criar_backup()

        passado = (
            datetime.now(timezone.utc)
            - timedelta(days=60)
        ).timestamp()

        os.utime(arquivo, (passado, passado))

        removidos = backup.limpar_backups_antigos()

        self.assertEqual(removidos, 0)

        self.assertTrue(arquivo.exists())

    def test_falha_integridade(self):

        with patch.object(
            backup,
            "verificar_integridade",
            return_value=False
        ):

            with self.assertRaises(RuntimeError):

                backup.criar_backup()

        self.assertEqual(
            list(self.backups.iterdir()),
            []
        )

    def test_sem_arquivos_temporarios(self):

        backup.criar_backup()

        temporarios = list(
            self.backups.glob("*.tmp")
        )

        self.assertEqual(temporarios, [])

    def test_conteudo_criptografado(self):

        arquivo = backup.criar_backup()

        conteudo = arquivo.read_bytes()

        self.assertNotIn(
            b"Cliente Teste",
            conteudo
        )

        self.assertFalse(
            conteudo.startswith(b"SQLite format 3")
        )


    def test_banco_legado_bloqueado(self):

        with closing(
            sqlite3.connect(self.banco)
        ) as conexao:

            conexao.execute(
                "DROP TABLE seguranca_dados"
            )

            conexao.commit()

        with self.assertRaises(PermissionError):

            backup.criar_backup()

        self.assertEqual(
            list(self.backups.iterdir()),
            []
        )


    def test_controle_externo_ausente(self):

        with patch(
            "registro_instalacao.consultar_versao_obrigatoria",
            return_value=0
        ):

            with self.assertRaises(PermissionError):

                backup.criar_backup()


    def test_bloqueio_seguranca(self):

        with patch(
            "controle_inicializacao.bloqueio_inicializacao_existe",
            return_value=True
        ):

            with self.assertRaises(PermissionError):

                backup.criar_backup()


    def test_preservar_backup_legado(self):

        legado = self.backups / "escritorio_legado.db"

        legado.write_bytes(b"Backup legado")

        passado = (
            datetime.now(timezone.utc)
            - timedelta(days=60)
        ).timestamp()

        os.utime(legado, (passado, passado))

        backup.criar_backup()

        backup.limpar_backups_antigos()

        self.assertTrue(legado.exists())
        

    def test_preservar_ultimo_backup_valido(self):

        valido = backup.criar_backup()

        corrompido = backup.criar_backup()

        corrompido.write_bytes(b"Backup corrompido")

        passado = (
            datetime.now(timezone.utc)
            - timedelta(days=60)
        ).timestamp()

        os.utime(valido, (passado, passado))

        removidos = backup.limpar_backups_antigos()

        self.assertEqual(removidos, 0)

        self.assertTrue(valido.exists())

        self.assertTrue(corrompido.exists())


    def test_preservar_backups_invalidos(self):

        primeiro = backup.criar_backup()

        segundo = backup.criar_backup()

        primeiro.write_bytes(b"Arquivo invalido")

        segundo.write_bytes(b"Arquivo invalido")

        passado = (
            datetime.now(timezone.utc)
            - timedelta(days=60)
        ).timestamp()

        os.utime(primeiro, (passado, passado))

        os.utime(segundo, (passado, passado))

        removidos = backup.limpar_backups_antigos()

        self.assertEqual(removidos, 0)

        self.assertTrue(primeiro.exists())

        self.assertTrue(segundo.exists())
        

if __name__ == "__main__":

    unittest.main()

    