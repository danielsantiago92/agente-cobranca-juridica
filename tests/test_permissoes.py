
import unittest

from permissoes import (
    obter_paginas_permitidas,
    verificar_permissao,
    exigir_permissao
)


class TestPermissoes(unittest.TestCase):

    def test_paginas_administrador(self):

        paginas = obter_paginas_permitidas(
            "ADMINISTRADOR"
        )

        self.assertEqual(len(paginas), 11)


    def test_paginas_financeiro(self):

        paginas = obter_paginas_permitidas(
            "FINANCEIRO"
        )

        self.assertEqual(len(paginas), 8)


    def test_paginas_consulta(self):

        paginas = obter_paginas_permitidas(
            "CONSULTA"
        )

        self.assertEqual(
            paginas,
            ["Visão geral"]
        )


    def test_perfil_inexistente(self):

        paginas = obter_paginas_permitidas(
            "DESCONHECIDO"
        )

        self.assertEqual(paginas, [])


    def test_administrador_acessa_usuarios(self):

        self.assertTrue(
            verificar_permissao(
                "ADMINISTRADOR",
                "Usuários"
            )
        )


    def test_administrador_acessa_aprovacoes(self):

        self.assertTrue(
            verificar_permissao(
                "ADMINISTRADOR",
                "Aprovações"
            )
        )


    def test_financeiro_acessa_clientes(self):

        self.assertTrue(
            verificar_permissao(
                "FINANCEIRO",
                "Clientes"
            )
        )


    def test_financeiro_acessa_relatorios(self):

        self.assertTrue(
            verificar_permissao(
                "FINANCEIRO",
                "Relatórios"
            )
        )


    def test_financeiro_nao_acessa_usuarios(self):

        self.assertFalse(
            verificar_permissao(
                "FINANCEIRO",
                "Usuários"
            )
        )


    def test_financeiro_nao_acessa_aprovacoes(self):

        self.assertFalse(
            verificar_permissao(
                "FINANCEIRO",
                "Aprovações"
            )
        )


    def test_financeiro_nao_acessa_auditoria(self):

        self.assertFalse(
            verificar_permissao(
                "FINANCEIRO",
                "Auditoria"
            )
        )


    def test_consulta_nao_acessa_clientes(self):

        self.assertFalse(
            verificar_permissao(
                "CONSULTA",
                "Clientes"
            )
        )


    def test_pagina_inexistente(self):

        self.assertFalse(
            verificar_permissao(
                "ADMINISTRADOR",
                "Pagina inexistente"
            )
        )


    def test_exigir_permissao_autorizada(self):

        exigir_permissao(
            "ADMINISTRADOR",
            "Usuários"
        )


    def test_exigir_permissao_negada(self):

        with self.assertRaises(PermissionError):

            exigir_permissao(
                "FINANCEIRO",
                "Usuários"
            )


    def test_exigir_permissao_perfil_invalido(self):

        with self.assertRaises(PermissionError):

            exigir_permissao(
                "DESCONHECIDO",
                "Visão geral"
            )


if __name__ == "__main__":

    unittest.main()

