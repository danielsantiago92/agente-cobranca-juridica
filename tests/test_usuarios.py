
import unittest
import sqlite3

from usuarios import (
    criar_tabela_usuarios,
    cadastrar_usuario,
    autenticar_usuario,
    consultar_usuarios
)

class TestUsuarios(unittest.TestCase):

    def setUp(self):

        self.conexao = sqlite3.connect(":memory:")

        self.conexao.row_factory = sqlite3.Row

        criar_tabela_usuarios(self.conexao)

        self.senha = "SenhaFicticia2026!"

        self.id_usuario = cadastrar_usuario(
            self.conexao,
            "Administrador Teste",
            "admin",
            self.senha,
            "ADMINISTRADOR"
        )

        self.conexao.commit()

    def tearDown(self):

        self.conexao.close()

    def test_cadastrar_usuario(self):

        self.assertEqual(
            self.id_usuario,
            1
        )

    def test_autenticacao_correta(self):

        usuario = autenticar_usuario(
            self.conexao,
            "admin",
            self.senha
        )

        self.assertIsNotNone(usuario)

        self.assertEqual(
            usuario["perfil"],
            "ADMINISTRADOR"
        )

    def test_senha_incorreta(self):

        usuario = autenticar_usuario(
            self.conexao,
            "admin",
            "SenhaErrada"
        )

        self.assertIsNone(usuario)

    def test_usuario_inexistente(self):

        usuario = autenticar_usuario(
            self.conexao,
            "inexistente",
            self.senha
        )

        self.assertIsNone(usuario)

    def test_usuario_inativo(self):

        self.conexao.execute("""
            UPDATE usuarios
            SET ativo = 0
            WHERE id_usuario = 1
        """)

        usuario = autenticar_usuario(
            self.conexao,
            "admin",
            self.senha
        )

        self.assertIsNone(usuario)

    def test_usuario_duplicado(self):

        with self.assertRaises(
            sqlite3.IntegrityError
        ):

            cadastrar_usuario(
                self.conexao,
                "Outro Administrador",
                "admin",
                self.senha,
                "ADMINISTRADOR"
            )

    def test_perfil_invalido(self):

        with self.assertRaises(ValueError):

            cadastrar_usuario(
                self.conexao,
                "Usuario Teste",
                "teste",
                self.senha,
                "INVALIDO"
            )

    def test_nome_vazio(self):

        with self.assertRaises(ValueError):

            cadastrar_usuario(
                self.conexao,
                "",
                "teste",
                self.senha,
                "FINANCEIRO"
            )

    def test_usuario_vazio(self):

        with self.assertRaises(ValueError):

            cadastrar_usuario(
                self.conexao,
                "Usuario Teste",
                "",
                self.senha,
                "FINANCEIRO"
            )

    def test_senha_curta(self):

        with self.assertRaises(ValueError):

            cadastrar_usuario(
                self.conexao,
                "Usuario Teste",
                "teste",
                "123",
                "FINANCEIRO"
            )

    def test_normalizar_usuario(self):

        usuario = autenticar_usuario(
            self.conexao,
            " ADMIN ",
            self.senha
        )

        self.assertIsNotNone(usuario)

    def test_consultar_usuarios(self):

        usuarios = consultar_usuarios(
            self.conexao
        )

        self.assertEqual(
            len(usuarios),
            1
        )

        self.assertEqual(
            usuarios[0]["usuario"],
            "admin"
        )

    def test_consulta_sem_hash(self):

        usuarios = consultar_usuarios(
            self.conexao
        )

        self.assertNotIn(
            "senha_hash",
            usuarios[0].keys()
        )

    def test_senha_nao_armazenada_em_texto(self):

        registro = self.conexao.execute("""
            SELECT senha_hash
            FROM usuarios
            WHERE id_usuario = 1
        """).fetchone()

        self.assertNotEqual(
            registro["senha_hash"],
            self.senha
        )

        self.assertTrue(
            registro["senha_hash"].startswith(
                "$argon2id$"
            )
        )

if __name__ == "__main__":

    unittest.main()

    