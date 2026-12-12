import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import gerar_chave

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade
)

from migrar_chave import (
    validar_recuperacao_migracao
)


class TestIdentidadeMigracao(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        self.arquivo = (
            self.raiz / "recuperacao.rec"
        )

        self.chave = gerar_chave()

        self.senha = "SenhaFicticiaTeste2026!"

        self.conteudo = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        self.arquivo.write_bytes(
            self.conteudo
        )

        self.identidade = calcular_identidade(
            self.arquivo
        )

    def validar(self):

        return validar_recuperacao_migracao(
            self.arquivo,
            self.senha,
            self.chave,
            identidade_esperada=self.identidade
        )

    def test_recuperacao_valida(self):

        self.assertTrue(
            self.validar()
        )

    def test_identidade_incorreta(self):

        self.identidade = "0" * 64

        with self.assertRaises(ValueError):

            self.validar()

    def test_identidade_ausente(self):

        with self.assertRaises(TypeError):

            validar_recuperacao_migracao(
                self.arquivo,
                self.senha,
                self.chave
            )

    def test_identidade_vazia(self):

        self.identidade = ""

        with self.assertRaises(ValueError):

            self.validar()

    def test_identidade_invalida(self):

        self.identidade = "z" * 64

        with self.assertRaises(ValueError):

            self.validar()

    def test_identidade_tipo_invalido(self):

        self.identidade = None

        with self.assertRaises(TypeError):

            self.validar()

    def test_identidade_maiuscula(self):

        self.identidade = (
            self.identidade.upper()
        )

        self.assertTrue(
            self.validar()
        )

    def test_senha_incorreta(self):

        self.senha = "SenhaIncorretaTeste2026!"

        with self.assertRaises(ValueError):

            self.validar()

    def test_chave_diferente(self):

        self.chave = gerar_chave()

        with self.assertRaises(RuntimeError):

            self.validar()

    def test_chave_original_invalida(self):

        self.chave = b"chave_invalida"

        with self.assertRaises(ValueError):

            self.validar()

    def test_arquivo_inexistente(self):

        self.arquivo.unlink()

        with self.assertRaises(FileNotFoundError):

            self.validar()

    def test_arquivo_alterado(self):

        alterado = bytearray(
            self.conteudo
        )

        alterado[-1] ^= 1

        self.arquivo.write_bytes(
            bytes(alterado)
        )

        with self.assertRaises(ValueError):

            self.validar()

    def test_preservar_recuperacao(self):

        self.assertTrue(
            self.validar()
        )

        self.assertEqual(
            self.arquivo.read_bytes(),
            self.conteudo
        )

    def test_nao_descriptografar_identidade_incorreta(self):

        self.identidade = "0" * 64

        with patch(
            "migrar_chave.recuperar_chave_protegida"
        ) as recuperar:

            with self.assertRaises(ValueError):

                self.validar()

            recuperar.assert_not_called()

    def test_leitura_unica(self):

        with patch(
            "migrar_chave.ler_conteudo_recuperacao",
            return_value=self.conteudo
        ) as leitura:

            self.assertTrue(
                self.validar()
            )

            leitura.assert_called_once_with(
                self.arquivo
            )

    def test_mesmos_bytes_validados_e_recuperados(self):

        from migrar_chave import (
            validar_identidade_conteudo,
            recuperar_chave_protegida
        )

        with patch(
            "migrar_chave.validar_identidade_conteudo",
            wraps=validar_identidade_conteudo
        ) as identidade, patch(
            "migrar_chave.recuperar_chave_protegida",
            wraps=recuperar_chave_protegida
        ) as recuperar:

            self.assertTrue(
                self.validar()
            )

            identidade.assert_called_once()

            recuperar.assert_called_once()

            conteudo_validado = (
                identidade.call_args.args[0]
            )

            conteudo_recuperado = (
                recuperar.call_args.args[0]
            )

            self.assertIs(
                conteudo_validado,
                conteudo_recuperado
            )


if __name__ == "__main__":

    unittest.main()
