import unittest

from unittest.mock import patch

import dashboard


class TestSegurancaDashboard(unittest.TestCase):

    def test_bloquear_antes_do_login(self):

        with patch(
            "dashboard.exigir_seguranca_operacional",
            side_effect=PermissionError
        ), patch(
            "dashboard.verificar_login"
        ) as login, patch(
            "dashboard.carregar_dados"
        ) as dados, patch(
            "dashboard.st.error"
        ) as mensagem, patch(
            "dashboard.st.stop",
            side_effect=SystemExit
        ) as parar:

            with self.assertRaises(SystemExit):
                dashboard.main()

            login.assert_not_called()
            dados.assert_not_called()
            mensagem.assert_called_once()
            parar.assert_called_once()

    def test_seguranca_aprovada_permite_login(self):

        with patch(
            "dashboard.exigir_seguranca_operacional",
            return_value=True
        ) as seguranca, patch(
            "dashboard.verificar_login",
            side_effect=SystemExit
        ) as login:

            with self.assertRaises(SystemExit):
                dashboard.main()

            seguranca.assert_called_once()
            login.assert_called_once()


if __name__ == "__main__":
    unittest.main()

    