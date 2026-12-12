import sqlite3
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import gerar_chave, criar_criptografador
from proteger_backup import proteger_backup
from cryptography.fernet import InvalidToken

from proteger_backup import recuperar_backup_protegido


class TestProtegerBackup(unittest.TestCase):

    def setUp(self):

        pasta = TemporaryDirectory()

        self.addCleanup(pasta.cleanup)

        self.arquivo = Path(pasta.name) / "teste.db"

        self.chave = gerar_chave()

        conexao = sqlite3.connect(self.arquivo)

        try:

            conexao.execute("""
                CREATE TABLE clientes (
                    nome TEXT
                )
            """)

            conexao.execute("""
                INSERT INTO clientes
                VALUES ('Cliente Teste')
            """)

            conexao.commit()

        finally:

            conexao.close()

    def proteger(self):

        with patch(
            "proteger_backup.carregar_chave_mestra",
            return_value=self.chave
        ), patch(
            "proteger_backup.validar_banco"
        ):

            return proteger_backup(self.arquivo)

    def test_criar_backup_protegido(self):

        destino = self.proteger()

        self.assertTrue(destino.is_file())
        self.assertEqual(destino.suffix, ".enc")

    def test_recuperar_conteudo_original(self):

        destino = self.proteger()

        criptografador = criar_criptografador(
            self.chave
        )

        recuperado = criptografador.decrypt(
            destino.read_bytes()
        )

        self.assertEqual(
            recuperado,
            self.arquivo.read_bytes()
        )

    def test_chave_incorreta(self):

        destino = self.proteger()

        criptografador = criar_criptografador(
            gerar_chave()
        )

        with self.assertRaises(InvalidToken):

            criptografador.decrypt(
                destino.read_bytes()
            )

    def test_backup_adulterado(self):

        destino = self.proteger()

        conteudo = bytearray(destino.read_bytes())

        conteudo[len(conteudo) // 2] ^= 1

        criptografador = criar_criptografador(
            self.chave
        )

        with self.assertRaises(InvalidToken):

            criptografador.decrypt(bytes(conteudo))

    def test_original_preservado(self):

        original = self.arquivo.read_bytes()

        self.proteger()

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )

    def test_nao_sobrescrever_backup(self):

        destino = self.proteger()

        original = destino.read_bytes()

        with self.assertRaises(FileExistsError):

            self.proteger()

        self.assertEqual(
            destino.read_bytes(),
            original
        )

    def test_arquivo_inexistente(self):

        self.arquivo.unlink()

        with self.assertRaises(FileNotFoundError):

            self.proteger()

    def test_falha_validacao(self):

        with patch(
            "proteger_backup.carregar_chave_mestra",
            return_value=self.chave
        ), patch(
            "proteger_backup.validar_banco",
            side_effect=RuntimeError("Falha")
        ):

            with self.assertRaises(RuntimeError):

                proteger_backup(self.arquivo)

        self.assertFalse(
            self.arquivo.with_suffix(".enc").exists()
        )

    def recuperar(self, arquivo):

        with patch(
            "proteger_backup.carregar_chave_mestra",
            return_value=self.chave
        ), patch(
            "proteger_backup.validar_banco"
        ):

            return recuperar_backup_protegido(
                arquivo
            )

    def test_recuperacao_backup_protegido(self):

        destino = self.proteger()

        recuperado = self.recuperar(destino)

        self.assertEqual(
            recuperado,
            self.arquivo.read_bytes()
        )

    def test_recuperacao_chave_incorreta(self):

        destino = self.proteger()

        with patch(
            "proteger_backup.carregar_chave_mestra",
            return_value=gerar_chave()
        ):

            with self.assertRaises(InvalidToken):

                recuperar_backup_protegido(
                    destino
                )

    def test_recuperacao_backup_adulterado(self):

        destino = self.proteger()

        conteudo = bytearray(destino.read_bytes())

        conteudo[len(conteudo) // 2] ^= 1

        destino.write_bytes(bytes(conteudo))

        with self.assertRaises(InvalidToken):

            self.recuperar(destino)

    def test_recuperacao_formato_invalido(self):

        with self.assertRaises(ValueError):

            self.recuperar(self.arquivo)

    def test_recuperacao_falha_integridade(self):

        destino = self.proteger()

        with patch(
            "proteger_backup.carregar_chave_mestra",
            return_value=self.chave
        ), patch(
            "proteger_backup.validar_banco",
            side_effect=RuntimeError("Falha")
        ):

            with self.assertRaises(RuntimeError):

                recuperar_backup_protegido(
                    destino
                )
                

if __name__ == "__main__":

    unittest.main()

    