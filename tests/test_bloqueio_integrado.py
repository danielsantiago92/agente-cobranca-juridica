import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gerenciar_chaves import (
    criar_chave_protegida,
    obter_caminho_chave,
    obter_pasta_seguranca,
    validar_chave_protegida
)

from estado_instalacao import (
    obter_caminho_registro
)


class TestBloqueioIntegrado(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        self.local = self.raiz / "local"

        self.projeto = self.raiz / "projeto"

        self.onedrive = self.raiz / "onedrive"

        self.local.mkdir()

        self.projeto.mkdir()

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

        self.arquivo = obter_caminho_chave()

    def criar_evidencia(self, caminho):

        caminho.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        caminho.write_bytes(
            b"Evidencia ficticia"
        )

        return caminho

    def verificar_bloqueio(self):

        with patch(
            "gerenciar_chaves.gerar_chave"
        ) as gerar, patch(
            "gerenciar_chaves.proteger_chave"
        ) as proteger:

            with self.assertRaises(
                PermissionError
            ):

                criar_chave_protegida(
                    inicializacao_autorizada=True
                )

            gerar.assert_not_called()

            proteger.assert_not_called()

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_bloquear_banco_existente(self):

        evidencia = self.criar_evidencia(
            self.projeto
            / "dados"
            / "escritorio.db"
        )

        self.verificar_bloqueio()

        self.assertEqual(
            evidencia.read_bytes(),
            b"Evidencia ficticia"
        )

    def test_bloquear_backup_existente(self):

        self.criar_evidencia(
            self.projeto
            / "backups"
            / "backup.db"
        )

        self.verificar_bloqueio()

    def test_bloquear_recuperacao_banco(self):

        self.criar_evidencia(
            self.projeto
            / "recuperacao"
            / "recuperado.db"
        )

        self.verificar_bloqueio()

    def test_bloquear_registro_existente(self):

        self.criar_evidencia(
            obter_caminho_registro()
        )

        self.verificar_bloqueio()

    def test_bloquear_recuperacao_local(self):

        self.criar_evidencia(
            obter_pasta_seguranca()
            / "recuperacao"
            / "chave_recuperacao.rec"
        )

        self.verificar_bloqueio()

    def test_bloquear_recuperacao_externa(self):

        self.criar_evidencia(
            self.onedrive
            / "AgenteCobranca_Seguranca"
            / "chave_recuperacao.rec"
        )

        self.verificar_bloqueio()

    def test_bloquear_onedrive_ausente(self):

        self.onedrive.rmdir()

        self.verificar_bloqueio()

    def test_bloquear_onedrive_nao_configurado(self):

        with patch.dict(
            os.environ,
            {"OneDrive": ""}
        ):

            self.verificar_bloqueio()

    def test_bloquear_sem_autorizacao(self):

        with self.assertRaises(
            PermissionError
        ):

            criar_chave_protegida()

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_bloquear_falha_diagnostico(self):

        with patch(
            "estado_instalacao.investigar_instalacao",
            side_effect=OSError(
                "Falha ficticia"
            )
        ):

            with self.assertRaises(
                RuntimeError
            ):

                criar_chave_protegida(
                    inicializacao_autorizada=True
                )

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_nao_criar_pasta_seguranca(self):

        self.criar_evidencia(
            self.projeto
            / "dados"
            / "escritorio.db"
        )

        self.verificar_bloqueio()

        self.assertFalse(
            obter_pasta_seguranca().exists()
        )

    def test_permitir_ambiente_sem_evidencias(self):

        arquivo = criar_chave_protegida(
            inicializacao_autorizada=True
        )

        self.assertTrue(
            arquivo.is_file()
        )

        self.assertTrue(
            validar_chave_protegida()
        )

    def test_preservar_chave_existente(self):

        arquivo = criar_chave_protegida(
            inicializacao_autorizada=True
        )

        original = arquivo.read_bytes()

        with self.assertRaises(
            FileExistsError
        ):

            criar_chave_protegida(
                inicializacao_autorizada=True
            )

        self.assertEqual(
            arquivo.read_bytes(),
            original
        )


if __name__ == "__main__":

    unittest.main()
