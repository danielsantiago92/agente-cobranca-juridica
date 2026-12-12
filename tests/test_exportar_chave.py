import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gerenciar_chaves import (
    criar_chave_mestra,
    carregar_chave_mestra,
    obter_caminho_chave
)

from exportar_chave import (
    obter_pasta_recuperacao,
    obter_caminho_recuperacao,
    exportar_chave,
    verificar_recuperacao
)

from recuperacao_chave import (
    recuperar_chave_protegida
)

class TestExportarChave(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA":
                self.temporario.name
            }
        )

        ambiente.start()


        self.projeto = (
            Path(os.environ["LOCALAPPDATA"])
            / "projeto"
        )

        self.onedrive = (
            Path(os.environ["LOCALAPPDATA"])
            / "onedrive"
        )

        self.projeto.mkdir(exist_ok=True)

        self.onedrive.mkdir(exist_ok=True)

        ambiente_onedrive = patch.dict(
            os.environ,
            {
                "OneDrive": str(self.onedrive)
            }
        )

        ambiente_onedrive.start()

        self.addCleanup(
            ambiente_onedrive.stop
        )

        projeto = patch(
            "estado_instalacao.PASTA_PROJETO",
            self.projeto
        )

        projeto.start()

        self.addCleanup(
            projeto.stop
        )

        self.addCleanup(
            ambiente.stop
        )

        criar_chave_mestra(inicializacao_autorizada=True)

        self.chave = carregar_chave_mestra()

        self.senha = (
            "SenhaFicticiaParaTeste2026!"
        )

    def test_pasta_recuperacao(self):

        esperado = (
            Path(self.temporario.name)
            / "AgenteCobrancaJuridica"
            / "seguranca"
            / "recuperacao"
        )

        self.assertEqual(
            obter_pasta_recuperacao(),
            esperado
        )

    def test_nome_arquivo(self):

        arquivo = obter_caminho_recuperacao()

        self.assertEqual(
            arquivo.name,
            "chave_recuperacao.rec"
        )

    def test_exportar_chave(self):

        arquivo = exportar_chave(
            self.senha
        )

        self.assertTrue(
            arquivo.is_file()
        )

    def test_tamanho_arquivo(self):

        arquivo = exportar_chave(
            self.senha
        )

        self.assertEqual(
            arquivo.stat().st_size,
            160
        )

    def test_conteudo_protegido(self):

        arquivo = exportar_chave(
            self.senha
        )

        self.assertNotEqual(
            arquivo.read_bytes(),
            self.chave
        )

    def test_recuperar_chave_exportada(self):

        arquivo = exportar_chave(
            self.senha
        )

        recuperado = recuperar_chave_protegida(
            arquivo.read_bytes(),
            self.senha
        )

        self.assertEqual(
            recuperado,
            self.chave
        )

    def test_verificar_recuperacao(self):

        arquivo = exportar_chave(
            self.senha
        )

        self.assertTrue(
            verificar_recuperacao(
                arquivo,
                self.senha
            )
        )

    def test_senha_incorreta(self):

        arquivo = exportar_chave(
            self.senha
        )

        with self.assertRaises(ValueError):

            verificar_recuperacao(
                arquivo,
                "SenhaIncorretaParaTeste!"
            )

    def test_impedir_sobrescrita(self):

        exportar_chave(self.senha)

        with self.assertRaises(FileExistsError):

            exportar_chave(self.senha)

    def test_preservar_arquivo_existente(self):

        arquivo = exportar_chave(
            self.senha
        )

        original = arquivo.read_bytes()

        with self.assertRaises(FileExistsError):

            exportar_chave(self.senha)

        self.assertEqual(
            arquivo.read_bytes(),
            original
        )

    def test_preservar_chave_mestra(self):

        arquivo_chave = obter_caminho_chave()

        original = arquivo_chave.read_bytes()

        exportar_chave(self.senha)

        self.assertEqual(
            arquivo_chave.read_bytes(),
            original
        )

    def test_senha_curta(self):

        with self.assertRaises(ValueError):

            exportar_chave("123456")

        self.assertFalse(
            obter_caminho_recuperacao().exists()
        )

    def test_chave_mestra_ausente(self):

        obter_caminho_chave().unlink()

        with self.assertRaises(FileNotFoundError):

            exportar_chave(self.senha)

        self.assertFalse(
            obter_caminho_recuperacao().exists()
        )

    def test_arquivo_recuperacao_ausente(self):

        with self.assertRaises(FileNotFoundError):

            verificar_recuperacao(
                obter_caminho_recuperacao(),
                self.senha
            )

    def test_arquivo_corrompido(self):

        arquivo = exportar_chave(
            self.senha
        )

        arquivo.write_bytes(
            b"conteudo_corrompido"
        )

        with self.assertRaises(ValueError):

            verificar_recuperacao(
                arquivo,
                self.senha
            )

    def test_limpeza_apos_falha(self):

        with patch(
            "exportar_chave.verificar_recuperacao",
            return_value=False
        ):

            with self.assertRaises(RuntimeError):

                exportar_chave(self.senha)

        self.assertFalse(
            obter_caminho_recuperacao().exists()
        )

        self.assertEqual(
            carregar_chave_mestra(),
            self.chave
        )

if __name__ == "__main__":

    unittest.main()


    