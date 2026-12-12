
import unittest

from seguranca import (
    gerar_hash_senha,
    verificar_senha
)


class TestSeguranca(unittest.TestCase):

    def setUp(self):

        self.senha = "SenhaFicticia2026!"

        self.hash_senha = gerar_hash_senha(
            self.senha
        )

    def test_gerar_hash(self):

        self.assertTrue(
            self.hash_senha.startswith("$argon2id$")
        )

    def test_senha_correta(self):

        self.assertTrue(
            verificar_senha(
                self.senha,
                self.hash_senha
            )
        )

    def test_senha_incorreta(self):

        self.assertFalse(
            verificar_senha(
                "SenhaErrada",
                self.hash_senha
            )
        )

    def test_senha_curta(self):

        with self.assertRaises(ValueError):

            gerar_hash_senha("123456")

    def test_hash_invalido(self):

        self.assertFalse(
            verificar_senha(
                self.senha,
                "hash_invalido"
            )
        )

    def test_hashes_diferentes(self):

        novo_hash = gerar_hash_senha(
            self.senha
        )

        self.assertNotEqual(
            self.hash_senha,
            novo_hash
        )


if __name__ == "__main__":

    unittest.main()

