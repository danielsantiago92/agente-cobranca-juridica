import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gerenciar_chaves import (
    obter_pasta_seguranca,
    obter_caminho_chave,
    criar_chave_mestra,
    criar_chave_protegida,
    carregar_chave_mestra,
    consultar_estado_armazenamento
)


class TestAutorizacaoChave(unittest.TestCase):

    def setUp(self):

        self.pasta = TemporaryDirectory()

        self.addCleanup(
            self.pasta.cleanup
        )

        self.ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": self.pasta.name
            }
        )

        self.ambiente.start()


        self.projeto = (
            Path(os.environ["LOCALAPPDATA"])
            / "projeto"
        )

        self.onedrive = (
            Path(os.environ["LOCALAPPDATA"])
            / "onedrive"
        )

        self.projeto.mkdir(
            parents=True,
            exist_ok=True
        )

        self.onedrive.mkdir(
            parents=True,
            exist_ok=True
        )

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
            self.ambiente.stop
        )

        self.arquivo = obter_caminho_chave()


    def test_mestra_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            criar_chave_mestra()

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_protegida_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            criar_chave_protegida()

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_autorizacao_false(self):

        with self.assertRaises(PermissionError):

            criar_chave_protegida(
                inicializacao_autorizada=False
            )

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_autorizacao_none(self):

        with self.assertRaises(PermissionError):

            criar_chave_protegida(
                inicializacao_autorizada=None
            )

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_autorizacao_numerica(self):

        with self.assertRaises(PermissionError):

            criar_chave_protegida(
                inicializacao_autorizada=1
            )

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_autorizacao_textual(self):

        with self.assertRaises(PermissionError):

            criar_chave_protegida(
                inicializacao_autorizada="True"
            )

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_autorizacao_posicional(self):

        with self.assertRaises(TypeError):

            criar_chave_protegida(True)

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_autorizacao_valida(self):

        arquivo = criar_chave_mestra(
            inicializacao_autorizada=True
        )

        self.assertTrue(
            arquivo.is_file()
        )

        self.assertEqual(
            consultar_estado_armazenamento(),
            "DPAPI"
        )


    def test_nao_gerar_sem_autorizacao(self):

        with patch(
            "gerenciar_chaves.gerar_chave"
        ) as gerar:

            with self.assertRaises(PermissionError):

                criar_chave_protegida()

            gerar.assert_not_called()


    def test_nao_proteger_sem_autorizacao(self):

        with patch(
            "gerenciar_chaves.proteger_chave"
        ) as proteger:

            with self.assertRaises(PermissionError):

                criar_chave_protegida()

            proteger.assert_not_called()


    def test_nao_criar_pasta_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            criar_chave_protegida()

        self.assertFalse(
            obter_pasta_seguranca().exists()
        )


    def test_preservar_chave_sem_autorizacao(self):

        criar_chave_protegida(
            inicializacao_autorizada=True
        )

        original = self.arquivo.read_bytes()

        with self.assertRaises(PermissionError):

            criar_chave_protegida()

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )


    def test_sobrescrita_com_autorizacao(self):

        criar_chave_protegida(
            inicializacao_autorizada=True
        )

        original = self.arquivo.read_bytes()

        chave_original = carregar_chave_mestra()

        with self.assertRaises(FileExistsError):

            criar_chave_protegida(
                inicializacao_autorizada=True
            )

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )

        self.assertEqual(
            carregar_chave_mestra(),
            chave_original
        )


if __name__ == "__main__":

    unittest.main()
