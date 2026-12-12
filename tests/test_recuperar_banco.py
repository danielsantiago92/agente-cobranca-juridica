
import unittest
import sqlite3
import tempfile

from pathlib import Path
from contextlib import closing, contextmanager
from unittest.mock import patch

import recuperar_banco as recuperacao

from testar_substituicao import criar_banco_teste


class TestRecuperarBanco(unittest.TestCase):

    def setUp(self):

        self.temporario = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporario.cleanup)

        self.pasta = Path(self.temporario.name)

        self.principal = self.pasta / "escritorio.db"
        self.origem = self.pasta / "origem.db"
        self.backup = self.pasta / "backup.enc"

        criar_banco_teste(self.origem)

        self.backup.write_bytes(b"backup ficticio")

        self.dados = self.origem.read_bytes()

        self.iniciar_patch(
            "recuperar_banco.CAMINHO_BANCO",
            self.principal
        )

        self.iniciar_patch(
            "recuperar_banco.abrir_backup_protegido",
            self.abrir_backup_simulado
        )

        self.iniciar_patch(
            "recuperar_banco.controlar_inicializacao",
            self.bloqueio_simulado
        )

        self.iniciar_patch(
            "recuperar_banco.validar_conteudo",
            recuperacao.validar_banco
        )

    def iniciar_patch(self, alvo, valor):

        substituicao = patch(alvo, valor)
        substituicao.start()
        self.addCleanup(substituicao.stop)

    @contextmanager
    def abrir_backup_simulado(self, arquivo):

        with closing(
            sqlite3.connect(":memory:")
        ) as conexao:

            conexao.deserialize(self.dados)

            conexao.row_factory = sqlite3.Row

            yield conexao

    @contextmanager
    def bloqueio_simulado(self, **kwargs):

        yield

    def executar_recuperacao(self):

        return recuperacao.recuperar_banco(
            self.backup,
            recuperacao_autorizada=True
        )

    def test_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            recuperacao.recuperar_banco(self.backup)

        self.assertFalse(self.principal.exists())

    def test_banco_existente_preservado(self):

        original = b"banco existente"

        self.principal.write_bytes(original)

        with self.assertRaises(FileExistsError):

            self.executar_recuperacao()

        self.assertEqual(
            self.principal.read_bytes(),
            original
        )

    def test_recuperacao_banco_ausente(self):

        resultado = self.executar_recuperacao()

        self.assertTrue(self.principal.is_file())

        self.assertEqual(
            resultado["modo"],
            "RECUPERACAO_CONCLUIDA"
        )

        self.assertEqual(
            self.principal.read_bytes(),
            self.dados
        )

    def test_backup_original_preservado(self):

        original = self.backup.read_bytes()

        self.executar_recuperacao()

        self.assertEqual(
            self.backup.read_bytes(),
            original
        )

    def test_arquivo_auxiliar_bloqueia(self):

        auxiliar = Path(str(self.principal) + "-wal")

        auxiliar.write_bytes(b"arquivo auxiliar")

        with self.assertRaises(RuntimeError):

            self.executar_recuperacao()

        self.assertFalse(self.principal.exists())

    def test_falha_validacao(self):

        with patch(
            "recuperar_banco.validar_conteudo",
            side_effect=RuntimeError("Falha simulada")
        ):

            with self.assertRaises(RuntimeError):

                self.executar_recuperacao()

        self.assertFalse(self.principal.exists())

    def test_falha_publicacao(self):

        with patch(
            "recuperar_banco.os.link",
            side_effect=OSError("Falha simulada")
        ):

            with self.assertRaises(OSError):

                self.executar_recuperacao()

        self.assertFalse(self.principal.exists())

        self.assertEqual(
            set(self.pasta.iterdir()),
            {self.origem, self.backup}
        )

    def test_segunda_recuperacao_bloqueada(self):

        self.executar_recuperacao()

        original = self.principal.read_bytes()

        with self.assertRaises(FileExistsError):

            self.executar_recuperacao()

        self.assertEqual(
            self.principal.read_bytes(),
            original
        )


if __name__ == "__main__":
    unittest.main()


