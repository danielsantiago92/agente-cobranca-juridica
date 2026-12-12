
import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gerenciar_chaves import (
    obter_pasta_seguranca,
    obter_caminho_chave
)

from estado_instalacao import (
    obter_caminho_registro,
    investigar_instalacao,
    classificar_instalacao,
    consultar_estado_instalacao
)


class TestEstadoInstalacao(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        self.projeto = self.raiz / "projeto"

        self.local = self.raiz / "local"

        self.onedrive = self.raiz / "onedrive"

        self.projeto.mkdir()

        self.local.mkdir()

        self.onedrive.mkdir()

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(self.local),
                "OneDrive": str(self.onedrive)
            }
        )

        ambiente.start()

        self.addCleanup(
            ambiente.stop
        )

        projeto = patch(
            "estado_instalacao.PASTA_PROJETO",
            self.projeto
        )

        projeto.start()

        self.addCleanup(
            projeto.stop
        )


    def criar_arquivo(self, caminho):

        caminho.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        caminho.write_bytes(
            b"Conteudo ficticio de teste"
        )

        return caminho


    def test_ambiente_vazio(self):

        self.assertEqual(
            consultar_estado_instalacao(),
            "SEM_EVIDENCIAS"
        )


    def test_chave_mestra_existente(self):

        self.criar_arquivo(
            obter_caminho_chave()
        )

        self.assertTrue(
            investigar_instalacao()["chave_mestra"]
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


    def test_registro_existente(self):

        self.criar_arquivo(
            obter_caminho_registro()
        )

        self.assertTrue(
            investigar_instalacao()["registro_instalacao"]
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


    def test_banco_dados_existente(self):

        self.criar_arquivo(
            self.projeto
            / "dados"
            / "escritorio.db"
        )

        self.assertTrue(
            investigar_instalacao()["banco_dados"]
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


    def test_backup_existente(self):

        self.criar_arquivo(
            self.projeto
            / "backups"
            / "backup.db"
        )

        self.assertTrue(
            investigar_instalacao()["backups"]
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


    def test_recuperacao_banco_existente(self):

        self.criar_arquivo(
            self.projeto
            / "recuperacao"
            / "restaurado.db"
        )

        self.assertTrue(
            investigar_instalacao()["recuperacao_banco"]
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


    def test_recuperacao_local_existente(self):

        self.criar_arquivo(
            obter_pasta_seguranca()
            / "recuperacao"
            / "chave_recuperacao.rec"
        )

        self.assertTrue(
            investigar_instalacao()["recuperacao_local"]
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


    def test_recuperacao_externa_existente(self):

        self.criar_arquivo(
            self.onedrive
            / "AgenteCobranca_Seguranca"
            / "chave_recuperacao.rec"
        )

        self.assertTrue(
            investigar_instalacao()["recuperacao_externa"]
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


    def test_onedrive_indisponivel(self):

        self.onedrive.rmdir()

        self.assertIsNone(
            investigar_instalacao()["recuperacao_externa"]
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INDETERMINADA"
        )


    def test_onedrive_nao_configurado(self):

        os.environ.pop(
            "OneDrive",
            None
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INDETERMINADA"
        )


    def test_evidencia_positiva_sem_onedrive(self):

        self.onedrive.rmdir()

        self.criar_arquivo(
            obter_caminho_registro()
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


    def test_diretorios_vazios(self):

        pastas = [
            self.projeto / "dados",
            self.projeto / "backups",
            self.projeto / "recuperacao",
            obter_pasta_seguranca() / "recuperacao",
            self.onedrive / "AgenteCobranca_Seguranca"
        ]

        for pasta in pastas:

            pasta.mkdir(
                parents=True,
                exist_ok=True
            )

        self.assertEqual(
            consultar_estado_instalacao(),
            "SEM_EVIDENCIAS"
        )


    def test_caminho_pasta_invalido(self):

        self.criar_arquivo(
            self.projeto / "backups"
        )

        with self.assertRaises(ValueError):

            investigar_instalacao()


    def test_evidencias_vazias(self):

        self.assertEqual(
            classificar_instalacao({}),
            "INDETERMINADA"
        )


    def test_diagnostico_nao_cria_arquivos(self):

        antes = set(
            self.raiz.rglob("*")
        )

        investigar_instalacao()

        depois = set(
            self.raiz.rglob("*")
        )

        self.assertEqual(
            antes,
            depois
        )


    def test_diagnostico_preserva_arquivos(self):

        arquivo = self.criar_arquivo(
            obter_caminho_chave()
        )

        original = arquivo.read_bytes()

        investigar_instalacao()

        self.assertEqual(
            arquivo.read_bytes(),
            original
        )


if __name__ == "__main__":

    unittest.main()
