
import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import gerar_chave

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from exportar_chave import (
    obter_caminho_recuperacao
)

from recuperacao_externa import (
    obter_caminho_externo
)

from validar_recuperacao_nuvem import (
    validar_recuperacao_nuvem
)

class TestDesacoplamentoChave(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        onedrive = self.raiz / "OneDrive"

        onedrive.mkdir()

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(
                    self.raiz / "Local"
                ),

                "OneDrive": str(onedrive)
            }
        )

        ambiente.start()

        self.addCleanup(
            ambiente.stop
        )

        self.chave = gerar_chave()

        self.senha = (
            "SenhaFicticiaDesacoplamento2026!"
        )

        self.download = (
            self.raiz
            / "chave_recuperacao.rec"
        )

    def preparar_recuperacao(self):

        conteudo = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        caminhos = [
            obter_caminho_recuperacao(),
            obter_caminho_externo(),
            self.download
        ]

        for caminho in caminhos:

            caminho.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            caminho.write_bytes(conteudo)

    def conferir_resultado(self, resultado):

        self.assertTrue(
            resultado["integridade_sha256"]
        )

        self.assertTrue(
            resultado["chave_identica"]
        )

        self.assertTrue(
            resultado["criptografia_funcional"]
        )

    def test_validacao_com_chave_explicita(self):

        self.preparar_recuperacao()

        resultado = validar_recuperacao_nuvem(
            self.download,
            self.senha,
            chave_esperada=self.chave
        )

        self.conferir_resultado(resultado)

    def test_independencia_do_gerenciador(self):

        self.preparar_recuperacao()

        with patch(
            "validar_recuperacao_nuvem."
            "carregar_chave_mestra",

            side_effect=RuntimeError(
                "Gerenciador indisponivel"
            )
        ) as carregar:

            resultado = validar_recuperacao_nuvem(
                self.download,
                self.senha,
                chave_esperada=self.chave
            )

            carregar.assert_not_called()

        self.conferir_resultado(resultado)

    def test_compatibilidade_chamada_antiga(self):

        self.preparar_recuperacao()

        with patch(
            "validar_recuperacao_nuvem."
            "carregar_chave_mestra",

            return_value=self.chave
        ) as carregar:

            resultado = validar_recuperacao_nuvem(
                self.download,
                self.senha
            )

            carregar.assert_called_once_with()

        self.conferir_resultado(resultado)

    def test_chave_explicita_invalida(self):

        self.preparar_recuperacao()

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                self.download,
                self.senha,
                chave_esperada=b"invalida"
            )

    def test_chave_explicita_diferente(self):

        self.preparar_recuperacao()

        outra_chave = gerar_chave()

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                self.download,
                self.senha,
                chave_esperada=outra_chave
            )

    def test_senha_incorreta(self):

        self.preparar_recuperacao()

        with self.assertRaises(ValueError):

            validar_recuperacao_nuvem(
                self.download,
                "SenhaIncorretaFicticia2026!",
                chave_esperada=self.chave
            )

    def test_preservar_arquivos(self):

        self.preparar_recuperacao()

        caminhos = [
            obter_caminho_recuperacao(),
            obter_caminho_externo(),
            self.download
        ]

        originais = {
            caminho: caminho.read_bytes()
            for caminho in caminhos
        }

        validar_recuperacao_nuvem(
            self.download,
            self.senha,
            chave_esperada=self.chave
        )

        for caminho in caminhos:

            self.assertEqual(
                caminho.read_bytes(),
                originais[caminho]
            )

    def test_parametro_exclusivamente_nomeado(self):

        with self.assertRaises(TypeError):

            validar_recuperacao_nuvem(
                self.download,
                self.senha,
                self.chave
            )

if __name__ == "__main__":

    unittest.main()

    