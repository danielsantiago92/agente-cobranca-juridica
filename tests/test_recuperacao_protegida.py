import sqlite3
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from substituir_banco import (
    simular_recuperacao_protegida
)

from restaurar_backup import TABELAS_OBRIGATORIAS


class TestRecuperacaoProtegida(unittest.TestCase):

    def setUp(self):

        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)

        self.pasta = Path(pasta.name)

        self.backups = self.pasta / "backup_legado"
        self.backups.mkdir()

        self.arquivo = self.backups / "backup.enc"
        self.arquivo.touch()

        conexao = sqlite3.connect(":memory:")

        try:

            for tabela in TABELAS_OBRIGATORIAS:

                conexao.execute(
                    f"CREATE TABLE {tabela} "
                    "(id INTEGER PRIMARY KEY)"
                )

            conexao.execute(
                "INSERT INTO clientes VALUES (1)"
            )

            conexao.commit()

            self.dados = conexao.serialize()

        finally:

            conexao.close()

    def simular(self, dados):

        with patch(
            "substituir_banco.obter_pasta_migracao",
            return_value=self.pasta
        ), patch(
            "substituir_banco.recuperar_backup_protegido",
            return_value=dados
        ):

            return simular_recuperacao_protegida(
                self.arquivo
            )

    def test_recuperacao_valida(self):

        resultado = self.simular(self.dados)

        self.assertTrue(resultado["integridade"])

        self.assertEqual(
            resultado["registros"]["clientes"], 1
        )

    def test_versao_legada(self):

        resultado = self.simular(self.dados)

        self.assertEqual(
            resultado["versao_criptografia"], 0
        )

    def test_limpeza_temporarios(self):

        self.simular(self.dados)

        self.assertEqual(
            list(self.backups.iterdir()),
            [self.arquivo]
        )

    def test_banco_invalido(self):

        with self.assertRaises(sqlite3.DatabaseError):

            self.simular(b"Banco invalido")

    def test_limpeza_apos_falha(self):

        with self.assertRaises(sqlite3.DatabaseError):

            self.simular(b"Banco invalido")

        self.assertEqual(
            list(self.backups.iterdir()),
            [self.arquivo]
        )

    def test_backup_fora_da_pasta(self):

        self.arquivo = self.pasta / "externo.enc"

        with self.assertRaises(ValueError):

            self.simular(self.dados)


if __name__ == "__main__":

    unittest.main()

    