import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gerenciar_chaves import (
    obter_caminho_chave,
    criar_chave_protegida,
    consultar_estado_armazenamento
)

from estado_instalacao import (
    obter_caminho_registro,
    consultar_estado_instalacao
)

from registro_instalacao import (
    criar_registro,
    carregar_registro,
    validar_registro
)


class TestRegistroInicializacao(unittest.TestCase):

    def setUp(self):

        temporario = TemporaryDirectory()

        self.addCleanup(
            temporario.cleanup
        )

        self.raiz = Path(
            temporario.name
        )

        self.local = self.raiz / "AppData"

        self.projeto = self.raiz / "Projeto"

        self.onedrive = self.raiz / "OneDrive"

        for pasta in (
            self.local,
            self.projeto,
            self.onedrive
        ):

            pasta.mkdir()

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(self.local),
                "OneDrive": str(self.onedrive)
            }
        )

        ambiente.start()

        self.addCleanup(
            ambiente.stop
        )

        projeto = patch(
            "estado_instalacao.PASTA_PROJETO",
            self.projeto
        )

        projeto.start()

        self.addCleanup(
            projeto.stop
        )

        self.arquivo = obter_caminho_chave()

        self.registro = obter_caminho_registro()

    def executar_inicializacao(self):

        return criar_chave_protegida(
            inicializacao_autorizada=True
        )

    def confirmar_chave_ausente(self):

        self.assertFalse(
            self.arquivo.exists()
        )

        self.assertEqual(
            consultar_estado_armazenamento(),
            "AUSENTE"
        )

    def test_criar_registro_na_inicializacao(self):

        self.executar_inicializacao()

        self.assertTrue(
            self.registro.is_file()
        )

        self.assertTrue(
            validar_registro(
                carregar_registro()
            )
        )

    def test_criar_chave_protegida(self):

        resultado = self.executar_inicializacao()

        self.assertEqual(
            resultado,
            self.arquivo
        )

        self.assertEqual(
            consultar_estado_armazenamento(),
            "DPAPI"
        )

    def test_instalacao_reconhecida(self):

        self.executar_inicializacao()

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )

    def test_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            criar_chave_protegida()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_registro_existente_bloqueia(self):

        criar_registro(
            registro_autorizado=True
        )

        original = self.registro.read_bytes()

        with self.assertRaises(PermissionError):

            self.executar_inicializacao()

        self.assertEqual(
            self.registro.read_bytes(),
            original
        )

        self.confirmar_chave_ausente()

    def test_banco_existente_bloqueia(self):

        banco = (
            self.projeto /
            "dados" /
            "escritorio.db"
        )

        banco.parent.mkdir()

        banco.write_bytes(
            b"Banco ficticio"
        )

        with self.assertRaises(PermissionError):

            self.executar_inicializacao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_falha_protecao_nao_cria_registro(self):

        with patch(
            "gerenciar_chaves.proteger_chave",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.executar_inicializacao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_protecao_invalida_nao_cria_registro(self):

        with patch(
            "gerenciar_chaves.validar_protecao",
            return_value=False
        ):

            with self.assertRaises(RuntimeError):

                self.executar_inicializacao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_falha_registro_impede_gravacao(self):

        with patch(
            "registro_instalacao.criar_registro",
            side_effect=OSError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(OSError):

                self.executar_inicializacao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_registro_antes_da_gravacao(self):

        abrir_original = Path.open

        def verificar_abertura(
            caminho,
            *args,
            **kwargs
        ):

            modo = kwargs.get(
                "mode",
                args[0] if args else "r"
            )

            if (
                caminho == self.arquivo
                and modo == "xb"
            ):

                self.assertTrue(
                    self.registro.is_file()
                )

                self.assertTrue(
                    validar_registro(
                        carregar_registro()
                    )
                )

            return abrir_original(
                caminho,
                *args,
                **kwargs
            )

        with patch.object(
            Path,
            "open",
            autospec=True,
            side_effect=verificar_abertura
        ) as abrir:

            self.executar_inicializacao()

            abrir.assert_any_call(
                self.arquivo,
                "xb"
            )

    def test_falha_final_preserva_registro(self):

        with patch(
            "gerenciar_chaves.carregar_chave_protegida",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.executar_inicializacao()

        self.confirmar_chave_ausente()

        self.assertTrue(
            self.registro.is_file()
        )

        self.assertTrue(
            validar_registro(
                carregar_registro()
            )
        )

    def test_bloquear_reinicio_apos_falha(self):

        with patch(
            "gerenciar_chaves.carregar_chave_protegida",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.executar_inicializacao()

        original = self.registro.read_bytes()

        with self.assertRaises(PermissionError):

            self.executar_inicializacao()

        self.assertEqual(
            self.registro.read_bytes(),
            original
        )

        self.confirmar_chave_ausente()


if __name__ == "__main__":

    unittest.main()
