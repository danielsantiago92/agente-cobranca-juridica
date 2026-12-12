
import sqlite3
import unittest

from usuarios import (
    criar_tabela_usuarios,
    cadastrar_usuario,
    autenticar_usuario,
    exigir_administrador,
    alterar_status_usuario
)


class TestGestaoUsuarios(unittest.TestCase):

    def setUp(self):

        self.conexao = sqlite3.connect(":memory:")

        self.conexao.row_factory = sqlite3.Row

        criar_tabela_usuarios(self.conexao)

        self.senha = "SenhaTeste123!"

        self.admin = cadastrar_usuario(
            self.conexao,
            "Administrador Teste",
            "admin",
            self.senha,
            "ADMINISTRADOR"
        )

        self.financeiro = cadastrar_usuario(
            self.conexao,
            "Financeiro Teste",
            "financeiro",
            self.senha,
            "FINANCEIRO"
        )

        self.consulta = cadastrar_usuario(
            self.conexao,
            "Consulta Teste",
            "consulta",
            self.senha,
            "CONSULTA"
        )

        self.conexao.commit()


    def tearDown(self):

        self.conexao.close()


    def test_administrador_autorizado(self):

        exigir_administrador(
            self.conexao,
            self.admin
        )


    def test_financeiro_nao_autorizado(self):

        with self.assertRaises(PermissionError):

            exigir_administrador(
                self.conexao,
                self.financeiro
            )


    def test_consulta_nao_autorizada(self):

        with self.assertRaises(PermissionError):

            exigir_administrador(
                self.conexao,
                self.consulta
            )


    def test_administrador_inexistente(self):

        with self.assertRaises(PermissionError):

            exigir_administrador(
                self.conexao,
                999
            )


    def test_administrador_inativo(self):

        self.conexao.execute("""
            UPDATE usuarios

            SET ativo = 0

            WHERE id_usuario = ?

        """, (self.admin,))

        with self.assertRaises(PermissionError):

            exigir_administrador(
                self.conexao,
                self.admin
            )


    def test_desativar_usuario(self):

        alterar_status_usuario(
            self.conexao,
            self.financeiro,
            False,
            self.admin
        )

        registro = self.conexao.execute("""
            SELECT ativo

            FROM usuarios

            WHERE id_usuario = ?

        """, (self.financeiro,)).fetchone()

        self.assertEqual(
            registro["ativo"],
            0
        )


    def test_usuario_desativado_nao_autentica(self):

        alterar_status_usuario(
            self.conexao,
            self.financeiro,
            False,
            self.admin
        )

        resultado = autenticar_usuario(
            self.conexao,
            "financeiro",
            self.senha
        )

        self.assertIsNone(resultado)


    def test_reativar_usuario(self):

        alterar_status_usuario(
            self.conexao,
            self.financeiro,
            False,
            self.admin
        )

        alterar_status_usuario(
            self.conexao,
            self.financeiro,
            True,
            self.admin
        )

        resultado = autenticar_usuario(
            self.conexao,
            "financeiro",
            self.senha
        )

        self.assertIsNotNone(resultado)


    def test_impedir_autodesativacao(self):

        with self.assertRaises(ValueError):

            alterar_status_usuario(
                self.conexao,
                self.admin,
                False,
                self.admin
            )


    def test_financeiro_nao_altera_usuario(self):

        with self.assertRaises(PermissionError):

            alterar_status_usuario(
                self.conexao,
                self.consulta,
                False,
                self.financeiro
            )


    def test_usuario_inexistente(self):

        with self.assertRaises(ValueError):

            alterar_status_usuario(
                self.conexao,
                999,
                False,
                self.admin
            )


if __name__ == "__main__":

    unittest.main()

