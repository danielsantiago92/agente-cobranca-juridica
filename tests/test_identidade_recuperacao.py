
import hashlib
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from criptografia import gerar_chave

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade,
    validar_identidade
)


class TestIdentidadeRecuperacao(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        self.arquivo = (
            self.raiz / "original.rec"
        )

        self.chave = gerar_chave()

        self.senha = (
            "SenhaFicticiaIdentidade2026!"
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


    def test_tamanho_identidade(self):

        self.assertEqual(
            len(self.identidade),
            64
        )


    def test_formato_hexadecimal(self):

        self.assertRegex(
            self.identidade,
            r"^[0-9a-f]{64}$"
        )


    def test_identidade_consistente(self):

        segunda = calcular_identidade(
            self.arquivo
        )

        self.assertEqual(
            self.identidade,
            segunda
        )


    def test_correspondencia_sha256(self):

        esperado = hashlib.sha256(
            self.conteudo
        ).hexdigest()

        self.assertEqual(
            self.identidade,
            esperado
        )


    def test_validar_original(self):

        self.assertTrue(
            validar_identidade(
                self.arquivo,
                self.identidade
            )
        )


    def test_rejeitar_arquivo_diferente(self):

        diferente = (
            self.raiz / "diferente.rec"
        )

        outra_chave = gerar_chave()

        diferente.write_bytes(
            proteger_chave_recuperacao(
                outra_chave,
                self.senha
            )
        )

        self.assertFalse(
            validar_identidade(
                diferente,
                self.identidade
            )
        )


    def test_rejeitar_adulteracao(self):

        conteudo = bytearray(
            self.conteudo
        )

        conteudo[-1] ^= 1

        self.arquivo.write_bytes(
            bytes(conteudo)
        )

        self.assertFalse(
            validar_identidade(
                self.arquivo,
                self.identidade
            )
        )


    def test_arquivo_inexistente(self):

        inexistente = (
            self.raiz / "inexistente.rec"
        )

        with self.assertRaises(
            FileNotFoundError
        ):

            calcular_identidade(
                inexistente
            )


    def test_extensao_invalida(self):

        invalido = (
            self.raiz / "original.txt"
        )

        invalido.write_bytes(
            self.conteudo
        )

        with self.assertRaises(ValueError):

            calcular_identidade(
                invalido
            )


    def test_tamanho_invalido(self):

        self.arquivo.write_bytes(
            b"conteudo_invalido"
        )

        with self.assertRaises(ValueError):

            calcular_identidade(
                self.arquivo
            )


    def test_tipo_identidade_invalido(self):

        with self.assertRaises(TypeError):

            validar_identidade(
                self.arquivo,
                123456
            )


    def test_identidade_curta(self):

        with self.assertRaises(ValueError):

            validar_identidade(
                self.arquivo,
                "abc123"
            )


    def test_caracteres_invalidos(self):

        with self.assertRaises(ValueError):

            validar_identidade(
                self.arquivo,
                "z" * 64
            )


    def test_identidade_maiuscula(self):

        self.assertTrue(
            validar_identidade(
                self.arquivo,
                self.identidade.upper()
            )
        )


    def test_preservar_arquivo_original(self):

        validar_identidade(
            self.arquivo,
            self.identidade
        )

        self.assertEqual(
            self.arquivo.read_bytes(),
            self.conteudo
        )


if __name__ == "__main__":

    unittest.main()

