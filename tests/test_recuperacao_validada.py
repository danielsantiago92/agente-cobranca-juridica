
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import gerar_chave

from recuperacao_chave import (
    proteger_chave_recuperacao,
    recuperar_chave_protegida
)

from identidade_recuperacao import (
    calcular_identidade,
    validar_identidade_conteudo
)

from restaurar_chave import (
    carregar_recuperacao_validada
)


class TestRecuperacaoValidada(unittest.TestCase):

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

        self.senha = (
            "SenhaFicticiaValidacao2026!"
        )

        self.conteudo = (
            proteger_chave_recuperacao(
                self.chave,
                self.senha
            )
        )

        self.arquivo.write_bytes(
            self.conteudo
        )

        self.identidade = calcular_identidade(
            self.arquivo
        )


    def test_recuperacao_valida(self):

        recuperada = carregar_recuperacao_validada(
            self.arquivo,
            self.senha,
            self.identidade
        )

        self.assertEqual(
            recuperada,
            self.chave
        )


    def test_identidade_incorreta(self):

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                self.arquivo,
                self.senha,
                "0" * 64
            )


    def test_senha_incorreta(self):

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                self.arquivo,
                "SenhaIncorretaFicticia2026!",
                self.identidade
            )


    def test_arquivo_alterado(self):

        alterado = bytearray(
            self.conteudo
        )

        alterado[-1] ^= 1

        self.arquivo.write_bytes(
            bytes(alterado)
        )

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                self.arquivo,
                self.senha,
                self.identidade
            )


    def test_arquivo_inexistente(self):

        self.arquivo.unlink()

        with self.assertRaises(
            FileNotFoundError
        ):

            carregar_recuperacao_validada(
                self.arquivo,
                self.senha,
                self.identidade
            )


    def test_extensao_invalida(self):

        invalido = (
            self.raiz / "recuperacao.txt"
        )

        invalido.write_bytes(
            self.conteudo
        )

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                invalido,
                self.senha,
                self.identidade
            )


    def test_tamanho_invalido(self):

        self.arquivo.write_bytes(
            b"conteudo_invalido"
        )

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                self.arquivo,
                self.senha,
                self.identidade
            )


    def test_identidade_curta(self):

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                self.arquivo,
                self.senha,
                "abc123"
            )


    def test_identidade_nao_hexadecimal(self):

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                self.arquivo,
                self.senha,
                "z" * 64
            )


    def test_tipo_identidade_invalido(self):

        with self.assertRaises(TypeError):

            carregar_recuperacao_validada(
                self.arquivo,
                self.senha,
                123456
            )


    def test_identidade_maiuscula(self):

        recuperada = carregar_recuperacao_validada(
            self.arquivo,
            self.senha,
            self.identidade.upper()
        )

        self.assertEqual(
            recuperada,
            self.chave
        )


    def test_preservar_arquivo(self):

        original = self.arquivo.read_bytes()

        carregar_recuperacao_validada(
            self.arquivo,
            self.senha,
            self.identidade
        )

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )


    def test_leitura_unica(self):

        with patch(
            "restaurar_chave.ler_conteudo_recuperacao",
            return_value=self.conteudo
        ) as leitura:

            recuperada = (
                carregar_recuperacao_validada(
                    self.arquivo,
                    self.senha,
                    self.identidade
                )
            )

        leitura.assert_called_once_with(
            self.arquivo
        )

        self.assertEqual(
            recuperada,
            self.chave
        )


    def test_bloquear_antes_descriptografia(self):

        with patch(
            "restaurar_chave.recuperar_chave_protegida"
        ) as recuperar:

            with self.assertRaises(ValueError):

                carregar_recuperacao_validada(
                    self.arquivo,
                    self.senha,
                    "0" * 64
                )

        recuperar.assert_not_called()


    def test_mesmos_bytes_validados(self):

        with patch(
            "restaurar_chave.validar_identidade_conteudo",
            wraps=validar_identidade_conteudo
        ) as validar:

            with patch(
                "restaurar_chave.recuperar_chave_protegida",
                wraps=recuperar_chave_protegida
            ) as recuperar:

                recuperada = (
                    carregar_recuperacao_validada(
                        self.arquivo,
                        self.senha,
                        self.identidade
                    )
                )

        validar.assert_called_once_with(
            self.conteudo,
            self.identidade
        )

        recuperar.assert_called_once_with(
            self.conteudo,
            self.senha
        )

        self.assertIs(
            validar.call_args.args[0],
            recuperar.call_args.args[0]
        )

        self.assertEqual(
            recuperada,
            self.chave
        )


if __name__ == "__main__":

    unittest.main()

