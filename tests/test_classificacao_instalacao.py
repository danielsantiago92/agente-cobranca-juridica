import unittest

from pathlib import Path
from unittest.mock import patch

from estado_instalacao import (
    EVIDENCIAS_OBRIGATORIAS,
    classificar_instalacao,
    caminho_existe,
    pasta_possui_arquivos,
    consultar_estado_instalacao
)


class TestClassificacaoInstalacao(unittest.TestCase):

    def setUp(self):

        self.evidencias = {

            campo: False

            for campo in EVIDENCIAS_OBRIGATORIAS
        }


    def test_evidencias_incompletas(self):

        evidencias = {
            "chave_mestra": False
        }

        self.assertEqual(
            classificar_instalacao(evidencias),
            "INDETERMINADA"
        )


    def test_evidencia_positiva_incompleta(self):

        evidencias = {
            "chave_mestra": True
        }

        self.assertEqual(
            classificar_instalacao(evidencias),
            "INSTALACAO_EXISTENTE"
        )


    def test_evidencias_nulas(self):

        self.assertEqual(
            classificar_instalacao(None),
            "INDETERMINADA"
        )


    def test_formato_lista(self):

        self.assertEqual(
            classificar_instalacao([]),
            "INDETERMINADA"
        )


    def test_formato_textual(self):

        self.assertEqual(
            classificar_instalacao("teste"),
            "INDETERMINADA"
        )


    def test_campo_desconhecido(self):

        evidencias = {
            "desconhecida": True
        }

        self.assertEqual(
            classificar_instalacao(evidencias),
            "INDETERMINADA"
        )


    def test_campo_adicional(self):

        self.evidencias["extra"] = False

        self.assertEqual(
            classificar_instalacao(self.evidencias),
            "INDETERMINADA"
        )


    def test_valor_numerico_zero(self):

        self.evidencias["chave_mestra"] = 0

        self.assertEqual(
            classificar_instalacao(self.evidencias),
            "INDETERMINADA"
        )


    def test_valor_numerico_um(self):

        self.evidencias["chave_mestra"] = 1

        self.assertEqual(
            classificar_instalacao(self.evidencias),
            "INDETERMINADA"
        )


    def test_valor_textual(self):

        self.evidencias["chave_mestra"] = "False"

        self.assertEqual(
            classificar_instalacao(self.evidencias),
            "INDETERMINADA"
        )


    def test_evidencia_nao_verificada(self):

        self.evidencias["recuperacao_externa"] = None

        self.assertEqual(
            classificar_instalacao(self.evidencias),
            "INDETERMINADA"
        )


    def test_todas_evidencias_negativas(self):

        self.assertEqual(
            classificar_instalacao(self.evidencias),
            "SEM_EVIDENCIAS"
        )


    def test_positiva_com_dados_invalidos(self):

        self.evidencias["registro_instalacao"] = True

        self.evidencias["chave_mestra"] = "invalido"

        self.assertEqual(
            classificar_instalacao(self.evidencias),
            "INSTALACAO_EXISTENTE"
        )


    def test_falha_acesso_caminho(self):

        with patch.object(
            Path,
            "lstat",
            side_effect=PermissionError(
                "Acesso negado"
            )
        ):

            with self.assertRaises(PermissionError):

                caminho_existe(
                    Path("caminho_ficticio")
                )


    def test_falha_leitura_diretorio(self):

        with patch(
            "estado_instalacao.caminho_existe",
            return_value=True
        ):

            with patch.object(
                Path,
                "is_dir",
                return_value=True
            ):

                with patch.object(
                    Path,
                    "iterdir",
                    side_effect=PermissionError(
                        "Acesso negado"
                    )
                ):

                    with self.assertRaises(
                        PermissionError
                    ):

                        pasta_possui_arquivos(
                            Path("pasta_ficticia")
                        )


    def test_falha_durante_diagnostico(self):

        with patch(
            "estado_instalacao.investigar_instalacao",
            side_effect=OSError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(OSError):

                consultar_estado_instalacao()


if __name__ == "__main__":

    unittest.main()
