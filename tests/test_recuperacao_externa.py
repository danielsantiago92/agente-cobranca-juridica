import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gerenciar_chaves import (
    criar_chave_mestra,
    carregar_chave_mestra
)

from exportar_chave import (
    exportar_chave,
    obter_caminho_recuperacao
)

from recuperacao_externa import (
    obter_pasta_onedrive,
    obter_caminho_externo,
    calcular_hash,
    comparar_arquivos,
    copiar_recuperacao
)

from validar_recuperacao_nuvem import (
    validar_recuperacao_nuvem
)


class TestRecuperacaoExterna(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        self.onedrive = (
            self.raiz / "OneDrive"
        )

        self.onedrive.mkdir()

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(
                    self.raiz / "AppData"
                ),

                "OneDrive": str(
                    self.onedrive
                )
            }
        )

        ambiente.start()


        self.projeto = (
            Path(os.environ["LOCALAPPDATA"])
            / "projeto"
        )

        self.projeto.mkdir(
            parents=True,
            exist_ok=True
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

        self.senha = (
            "SenhaFicticiaParaTeste2026!"
        )

        criar_chave_mestra(inicializacao_autorizada=True)

        self.chave = carregar_chave_mestra()

        self.origem = exportar_chave(
            self.senha
        )


    def simular_download(self):

        pasta = self.raiz / "Downloads"

        pasta.mkdir(exist_ok=True)

        arquivo = (
            pasta / "chave_recuperacao.rec"
        )

        arquivo.write_bytes(
            self.origem.read_bytes()
        )

        return arquivo


    def test_pasta_onedrive(self):

        self.assertEqual(
            obter_pasta_onedrive(),
            self.onedrive
        )


    def test_onedrive_nao_configurado(self):

        with patch.dict(os.environ):

            os.environ.pop(
                "OneDrive",
                None
            )

            with self.assertRaises(RuntimeError):

                obter_pasta_onedrive()


    def test_pasta_onedrive_inexistente(self):

        with patch.dict(
            os.environ,
            {
                "OneDrive": str(
                    self.raiz / "inexistente"
                )
            }
        ):

            with self.assertRaises(
                FileNotFoundError
            ):

                obter_pasta_onedrive()


    def test_caminho_externo(self):

        esperado = (
            self.onedrive
            / "AgenteCobranca_Seguranca"
            / "chave_recuperacao.rec"
        )

        self.assertEqual(
            obter_caminho_externo(),
            esperado
        )


    def test_calcular_hash(self):

        resultado = calcular_hash(
            self.origem
        )

        self.assertEqual(
            len(resultado),
            64
        )

        int(resultado, 16)


    def test_hashes_iguais(self):

        arquivo = self.simular_download()

        self.assertTrue(
            comparar_arquivos(
                self.origem,
                arquivo
            )
        )


    def test_hashes_diferentes(self):

        arquivo = self.simular_download()

        arquivo.write_bytes(
            b"conteudo_diferente"
        )

        self.assertFalse(
            comparar_arquivos(
                self.origem,
                arquivo
            )
        )


    def test_copiar_recuperacao(self):

        destino = copiar_recuperacao(
            self.senha
        )

        self.assertTrue(
            destino.is_file()
        )

        self.assertEqual(
            destino.stat().st_size,
            160
        )


    def test_integridade_copia(self):

        destino = copiar_recuperacao(
            self.senha
        )

        self.assertTrue(
            comparar_arquivos(
                self.origem,
                destino
            )
        )


    def test_impedir_sobrescrita(self):

        destino = copiar_recuperacao(
            self.senha
        )

        original = destino.read_bytes()

        with self.assertRaises(
            FileExistsError
        ):

            copiar_recuperacao(
                self.senha
            )

        self.assertEqual(
            destino.read_bytes(),
            original
        )


    def test_senha_incorreta(self):

        with self.assertRaises(ValueError):

            copiar_recuperacao(
                "SenhaIncorretaParaTeste!"
            )

        self.assertFalse(
            obter_caminho_externo().exists()
        )


    def test_origem_ausente(self):

        self.origem.unlink()

        with self.assertRaises(
            FileNotFoundError
        ):

            copiar_recuperacao(
                self.senha
            )


    def test_preservar_chave_mestra(self):

        copiar_recuperacao(
            self.senha
        )

        self.assertEqual(
            carregar_chave_mestra(),
            self.chave
        )


    def test_limpeza_apos_falha(self):

        with patch(
            "recuperacao_externa.comparar_arquivos",
            return_value=False
        ):

            with self.assertRaises(RuntimeError):

                copiar_recuperacao(
                    self.senha
                )

        self.assertFalse(
            obter_caminho_externo().exists()
        )

        self.assertTrue(
            self.origem.is_file()
        )


    def test_validar_download(self):

        arquivo = self.simular_download()

        resultado = validar_recuperacao_nuvem(
            arquivo,
            self.senha
        )

        self.assertEqual(
            resultado["tamanho_bytes"],
            160
        )

        self.assertTrue(
            resultado["integridade_sha256"]
        )

        self.assertTrue(
            resultado["chave_identica"]
        )

        self.assertTrue(
            resultado["criptografia_funcional"]
        )


    def test_download_inexistente(self):

        arquivo = (
            self.raiz / "inexistente.rec"
        )

        with self.assertRaises(
            FileNotFoundError
        ):

            validar_recuperacao_nuvem(
                arquivo,
                self.senha
            )


    def test_extensao_invalida(self):

        arquivo = (
            self.raiz / "arquivo.txt"
        )

        arquivo.write_bytes(
            self.origem.read_bytes()
        )

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                arquivo,
                self.senha
            )


    def test_rejeitar_arquivo_original(self):

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                self.origem,
                self.senha
            )


    def test_rejeitar_copia_sincronizada(self):

        destino = copiar_recuperacao(
            self.senha
        )

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                destino,
                self.senha
            )


    def test_download_corrompido(self):

        arquivo = self.simular_download()

        arquivo.write_bytes(
            b"arquivo_corrompido"
        )

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                arquivo,
                self.senha
            )


    def test_download_senha_incorreta(self):

        arquivo = self.simular_download()

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                arquivo,
                "SenhaIncorretaParaTeste!"
            )


    def test_download_adulterado(self):

        arquivo = self.simular_download()

        conteudo = bytearray(
            arquivo.read_bytes()
        )

        conteudo[40] = (
            ord("A")
            if conteudo[40] != ord("A")
            else ord("B")
        )

        arquivo.write_bytes(
            bytes(conteudo)
        )

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                arquivo,
                self.senha
            )


if __name__ == "__main__":

    unittest.main()


