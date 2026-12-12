import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from estado_instalacao import (
    obter_caminho_registro
)

from registro_instalacao import (
    criar_registro,
    carregar_registro,
    validar_registro,
    garantir_registro_instalacao
)


class TestGarantiaRegistro(unittest.TestCase):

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
                    self.raiz / "AppData"
                )
            }
        )

        ambiente.start()

        self.addCleanup(
            ambiente.stop
        )

        self.arquivo = obter_caminho_registro()

    def test_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            garantir_registro_instalacao()

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_autorizacao_falsa(self):

        with self.assertRaises(PermissionError):

            garantir_registro_instalacao(
                registro_autorizado=False
            )

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_autorizacao_numerica(self):

        with self.assertRaises(PermissionError):

            garantir_registro_instalacao(
                registro_autorizado=1
            )

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_autorizacao_textual(self):

        with self.assertRaises(PermissionError):

            garantir_registro_instalacao(
                registro_autorizado="True"
            )

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_criar_registro_ausente(self):

        resultado = garantir_registro_instalacao(
            registro_autorizado=True
        )

        self.assertEqual(
            resultado,
            self.arquivo
        )

        self.assertTrue(
            self.arquivo.is_file()
        )

        self.assertTrue(
            validar_registro(
                carregar_registro()
            )
        )

    def test_reutilizar_registro_existente(self):

        criar_registro(
            registro_autorizado=True
        )

        original = self.arquivo.read_bytes()

        with patch(
            "registro_instalacao.criar_registro"
        ) as criar:

            resultado = garantir_registro_instalacao(
                registro_autorizado=True
            )

            criar.assert_not_called()

        self.assertEqual(
            resultado,
            self.arquivo
        )

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )

    def test_preservar_identificador(self):

        garantir_registro_instalacao(
            registro_autorizado=True
        )

        original = carregar_registro()

        garantir_registro_instalacao(
            registro_autorizado=True
        )

        recuperado = carregar_registro()

        self.assertEqual(
            original["id_instalacao"],
            recuperado["id_instalacao"]
        )

        self.assertEqual(
            original,
            recuperado
        )

    def test_registro_corrompido(self):

        self.arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        original = b"Registro corrompido"

        self.arquivo.write_bytes(
            original
        )

        with patch(
            "registro_instalacao.criar_registro"
        ) as criar:

            with self.assertRaises(ValueError):

                garantir_registro_instalacao(
                    registro_autorizado=True
                )

            criar.assert_not_called()

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )

    def test_registro_com_campos_invalidos(self):

        self.arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        original = b"{}"

        self.arquivo.write_bytes(
            original
        )

        with self.assertRaises(ValueError):

            garantir_registro_instalacao(
                registro_autorizado=True
            )

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )

    def test_registro_inacessivel(self):

        with patch.object(
            Path,
            "lstat",
            side_effect=PermissionError(
                "Acesso negado"
            )
        ), patch(
            "registro_instalacao.criar_registro"
        ) as criar:

            with self.assertRaises(PermissionError):

                garantir_registro_instalacao(
                    registro_autorizado=True
                )

            criar.assert_not_called()

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_falha_na_criacao(self):

        with patch(
            "registro_instalacao.criar_registro",
            side_effect=OSError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(OSError):

                garantir_registro_instalacao(
                    registro_autorizado=True
                )

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_falha_na_leitura(self):

        criar_registro(
            registro_autorizado=True
        )

        original = self.arquivo.read_bytes()

        with patch(
            "registro_instalacao.carregar_registro",
            side_effect=OSError(
                "Falha simulada"
            )
        ), patch(
            "registro_instalacao.criar_registro"
        ) as criar:

            with self.assertRaises(OSError):

                garantir_registro_instalacao(
                    registro_autorizado=True
                )

            criar.assert_not_called()

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )


if __name__ == "__main__":

    unittest.main()
