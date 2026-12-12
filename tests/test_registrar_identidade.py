
import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import gerar_chave

from gerenciar_chaves import (
    obter_caminho_chave
)

from armazenamento_chave import (
    proteger_chave
)

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade,
    calcular_identidade_conteudo
)

from registrar_identidade import (
    registrar_identidade
)


class TestRegistrarIdentidade(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(
                    self.raiz / "Local"
                )
            }
        )

        ambiente.start()

        self.addCleanup(
            ambiente.stop
        )

        self.chave = gerar_chave()

        self.senha = (
            "SenhaFicticiaRegistro2026!"
        )

        self.arquivo_chave = (
            obter_caminho_chave()
        )

        self.arquivo_chave.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.arquivo_chave.write_bytes(
            self.chave
        )

        self.recuperacao = (
            self.raiz / "recuperacao.rec"
        )

        self.conteudo = (
            proteger_chave_recuperacao(
                self.chave,
                self.senha
            )
        )

        self.recuperacao.write_bytes(
            self.conteudo
        )


    def test_registrar_chave_legada(self):

        identidade = registrar_identidade(
            self.recuperacao,
            self.senha
        )

        self.assertEqual(
            identidade,
            calcular_identidade(
                self.recuperacao
            )
        )


    def test_registrar_chave_dpapi(self):

        protegido = proteger_chave(
            self.chave
        )

        self.arquivo_chave.write_bytes(
            protegido
        )

        identidade = registrar_identidade(
            self.recuperacao,
            self.senha
        )

        self.assertEqual(
            identidade,
            calcular_identidade(
                self.recuperacao
            )
        )


    def test_chave_mestra_ausente(self):

        self.arquivo_chave.unlink()

        with self.assertRaises(RuntimeError):

            registrar_identidade(
                self.recuperacao,
                self.senha
            )


    def test_chave_mestra_corrompida(self):

        self.arquivo_chave.write_bytes(
            b"chave_invalida"
        )

        with self.assertRaises(ValueError):

            registrar_identidade(
                self.recuperacao,
                self.senha
            )


    def test_senha_incorreta(self):

        with self.assertRaises(ValueError):

            registrar_identidade(
                self.recuperacao,
                "SenhaIncorretaFicticia2026!"
            )


    def test_recuperacao_outra_chave(self):

        outra_chave = gerar_chave()

        self.recuperacao.write_bytes(
            proteger_chave_recuperacao(
                outra_chave,
                self.senha
            )
        )

        with self.assertRaises(ValueError):

            registrar_identidade(
                self.recuperacao,
                self.senha
            )


    def test_recuperacao_inexistente(self):

        self.recuperacao.unlink()

        with self.assertRaises(
            FileNotFoundError
        ):

            registrar_identidade(
                self.recuperacao,
                self.senha
            )


    def test_extensao_invalida(self):

        invalido = (
            self.raiz / "recuperacao.txt"
        )

        invalido.write_bytes(
            self.conteudo
        )

        with self.assertRaises(ValueError):

            registrar_identidade(
                invalido,
                self.senha
            )


    def test_tamanho_invalido(self):

        self.recuperacao.write_bytes(
            b"conteudo_invalido"
        )

        with self.assertRaises(ValueError):

            registrar_identidade(
                self.recuperacao,
                self.senha
            )


    
    def test_leitura_unica_recuperacao(self):

        with patch(
            "registrar_identidade.ler_conteudo_recuperacao",
            return_value=self.conteudo
        ) as leitura:

            identidade = registrar_identidade(
                self.recuperacao,
                self.senha
            )

        leitura.assert_called_once_with(
            self.recuperacao
        )

        self.assertEqual(
            identidade,
            calcular_identidade(
                self.recuperacao
            )
        )

    def test_preservar_chave_mestra(self):

        original = (
            self.arquivo_chave.read_bytes()
        )

        registrar_identidade(
            self.recuperacao,
            self.senha
        )

        self.assertEqual(
            self.arquivo_chave.read_bytes(),
            original
        )


    def test_preservar_recuperacao(self):

        original = (
            self.recuperacao.read_bytes()
        )

        registrar_identidade(
            self.recuperacao,
            self.senha
        )

        self.assertEqual(
            self.recuperacao.read_bytes(),
            original
        )

    
    def test_identidade_dos_bytes_validados(self):

        with patch(
            "registrar_identidade.ler_conteudo_recuperacao",
            return_value=self.conteudo
        ):

            with patch(
                "registrar_identidade.calcular_identidade_conteudo",
                wraps=calcular_identidade_conteudo
            ) as calcular:

                registrar_identidade(
                    self.recuperacao,
                    self.senha
                )

        calcular.assert_called_once_with(
            self.conteudo
        )

    def test_alteracao_apos_leitura(self):

        identidade_original = calcular_identidade(
            self.recuperacao
        )

        def ler_e_alterar(arquivo):

            conteudo = arquivo.read_bytes()

            alterado = bytearray(conteudo)

            alterado[-1] ^= 1

            arquivo.write_bytes(
                bytes(alterado)
            )

            return conteudo

        with patch(
            "registrar_identidade.ler_conteudo_recuperacao",
            side_effect=ler_e_alterar
        ):

            identidade = registrar_identidade(
                self.recuperacao,
                self.senha
            )

        self.assertEqual(
            identidade,
            identidade_original
        )

        self.assertNotEqual(
            identidade,
            calcular_identidade(
                self.recuperacao
            )
        )


if __name__ == "__main__":

    unittest.main()
