import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gerenciar_chaves import (
    obter_caminho_chave,
    criar_chave_protegida
)

from estado_instalacao import (
    obter_caminho_registro
)

from registro_instalacao import (
    criar_registro,
    carregar_registro
)

from diagnostico_seguranca import (
    diagnosticar_seguranca
)

from recuperar_inicializacao import (
    avaliar_recuperacao
)


class TestIntegracaoRecuperarInicializacao(
    unittest.TestCase
):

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

        self.chave = obter_caminho_chave()

        self.registro = obter_caminho_registro()

        self.banco = (
            self.projeto
            / "dados"
            / "escritorio.db"
        )

        criar_registro(
            registro_autorizado=True
        )

        self.registro_original = (
            self.registro.read_bytes()
        )

    def fotografar_ambiente(self):

        estado = {}

        for caminho in self.raiz.rglob("*"):

            relativo = str(
                caminho.relative_to(self.raiz)
            )

            if caminho.is_dir():

                estado[relativo] = (
                    "PASTA",
                    None
                )

            else:

                estado[relativo] = (
                    "ARQUIVO",
                    caminho.read_bytes()
                )

        return estado

    def confirmar_preservacao(self):

        self.assertEqual(
            self.registro.read_bytes(),
            self.registro_original
        )

        self.assertFalse(
            self.chave.exists()
        )

    def test_diagnostico_real(self):

        self.assertEqual(
            diagnosticar_seguranca(),
            "POSSIVEL_INICIALIZACAO_INCOMPLETA"
        )

    def test_recuperacao_bloqueada(self):

        resultado = avaliar_recuperacao()

        self.assertEqual(
            resultado["status"],
            "RECUPERACAO_BLOQUEADA"
        )

        self.assertIs(
            resultado["nova_chave_autorizada"],
            False
        )

    def test_preservar_registro_original(self):

        avaliar_recuperacao()

        self.confirmar_preservacao()

    def test_preservar_identificador(self):

        original = carregar_registro()[
            "id_instalacao"
        ]

        avaliar_recuperacao()

        atual = carregar_registro()[
            "id_instalacao"
        ]

        self.assertEqual(
            original,
            atual
        )

    def test_nao_criar_chave(self):

        avaliar_recuperacao()

        self.assertFalse(
            self.chave.exists()
        )

    def test_nao_criar_banco(self):

        avaliar_recuperacao()

        self.assertFalse(
            self.banco.exists()
        )

    def test_ambiente_inalterado(self):

        antes = self.fotografar_ambiente()

        avaliar_recuperacao()

        depois = self.fotografar_ambiente()

        self.assertEqual(
            antes,
            depois
        )

    def test_banco_detectado_bloqueia(self):

        self.banco.parent.mkdir(
            parents=True
        )

        self.banco.write_bytes(
            b"Banco ficticio"
        )

        antes = self.fotografar_ambiente()

        with self.assertRaises(PermissionError):

            avaliar_recuperacao()

        self.assertEqual(
            antes,
            self.fotografar_ambiente()
        )

        self.confirmar_preservacao()

    def test_novas_evidencias_bloqueiam(self):

        pastas = (

            self.projeto / "backups",

            self.projeto / "recuperacao",

            self.chave.parent / "recuperacao",

            self.onedrive
            / "AgenteCobranca_Seguranca"
        )

        for pasta in pastas:

            with self.subTest(pasta=pasta.name):

                pasta.mkdir(
                    parents=True,
                    exist_ok=True
                )

                arquivo = pasta / "evidencia.bin"

                arquivo.write_bytes(
                    b"Evidencia ficticia"
                )

                try:

                    antes = (
                        self.fotografar_ambiente()
                    )

                    with self.assertRaises(
                        PermissionError
                    ):

                        avaliar_recuperacao()

                    self.assertEqual(
                        antes,
                        self.fotografar_ambiente()
                    )

                    self.confirmar_preservacao()

                finally:

                    arquivo.unlink()

    def test_onedrive_indeterminado_bloqueia(self):

        with patch.dict(os.environ):

            os.environ.pop(
                "OneDrive",
                None
            )

            antes = self.fotografar_ambiente()

            with self.assertRaises(PermissionError):

                avaliar_recuperacao()

            self.assertEqual(
                antes,
                self.fotografar_ambiente()
            )

        self.confirmar_preservacao()

    def test_registro_corrompido_bloqueia(self):

        self.registro.write_bytes(
            b"Registro corrompido"
        )

        antes = self.fotografar_ambiente()

        with self.assertRaises(PermissionError):

            avaliar_recuperacao()

        self.assertEqual(
            antes,
            self.fotografar_ambiente()
        )

    def test_inicializacao_continua_bloqueada(self):

        avaliar_recuperacao()

        antes = self.fotografar_ambiente()

        with self.assertRaises(PermissionError):

            criar_chave_protegida(
                inicializacao_autorizada=True
            )

        self.assertEqual(
            antes,
            self.fotografar_ambiente()
        )

        self.confirmar_preservacao()


if __name__ == "__main__":

    unittest.main()

    