import os
import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from registro_instalacao import (
    criar_registro,
    gerar_registro,
    consultar_estado_registro
)

from estado_instalacao import (
    obter_caminho_registro
)

class TestEstadoRegistro(unittest.TestCase):

    def setUp(self):

        temporario = TemporaryDirectory()

        self.addCleanup(
            temporario.cleanup
        )

        self.raiz = Path(
            temporario.name
        )

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(self.raiz)
            }
        )

        ambiente.start()

        self.addCleanup(
            ambiente.stop
        )

        self.arquivo = obter_caminho_registro()

    def gravar_conteudo(self, conteudo):

        self.arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.arquivo.write_bytes(
            conteudo
        )

    def gravar_registro(self, registro):

        conteudo = json.dumps(
            registro
        ).encode("utf-8")

        self.gravar_conteudo(
            conteudo
        )

    def test_registro_ausente(self):

        self.assertEqual(
            consultar_estado_registro(),
            "AUSENTE"
        )

    def test_registro_valido(self):

        criar_registro(
            registro_autorizado=True
        )

        self.assertEqual(
            consultar_estado_registro(),
            "VALIDO"
        )

    def test_registro_vazio(self):

        self.gravar_conteudo(b"")

        self.assertEqual(
            consultar_estado_registro(),
            "INVALIDO"
        )

    def test_json_corrompido(self):

        self.gravar_conteudo(
            b"{registro invalido"
        )

        self.assertEqual(
            consultar_estado_registro(),
            "INVALIDO"
        )

    def test_codificacao_invalida(self):

        self.gravar_conteudo(
            b"\xff\xfe\xff"
        )

        self.assertEqual(
            consultar_estado_registro(),
            "INVALIDO"
        )

    def test_estrutura_invalida(self):

        self.gravar_registro([])

        self.assertEqual(
            consultar_estado_registro(),
            "INVALIDO"
        )

    def test_campo_ausente(self):

        registro = gerar_registro()

        del registro["id_instalacao"]

        self.gravar_registro(
            registro
        )

        self.assertEqual(
            consultar_estado_registro(),
            "INVALIDO"
        )

    def test_versao_invalida(self):

        registro = gerar_registro()

        registro["versao"] = 999

        self.gravar_registro(
            registro
        )

        self.assertEqual(
            consultar_estado_registro(),
            "INVALIDO"
        )

    def test_identificador_invalido(self):

        registro = gerar_registro()

        registro["id_instalacao"] = (
            "identificador-invalido"
        )

        self.gravar_registro(
            registro
        )

        self.assertEqual(
            consultar_estado_registro(),
            "INVALIDO"
        )

    def test_falha_consulta_arquivo(self):

        with patch.object(
            Path,
            "lstat",
            side_effect=PermissionError(
                "Acesso negado"
            )
        ):

            self.assertEqual(
                consultar_estado_registro(),
                "INACESSIVEL"
            )

    def test_falha_leitura_registro(self):

        criar_registro(
            registro_autorizado=True
        )

        with patch(
            "registro_instalacao.carregar_registro",
            side_effect=PermissionError(
                "Acesso negado"
            )
        ):

            self.assertEqual(
                consultar_estado_registro(),
                "INACESSIVEL"
            )

    def test_registro_desaparece_durante_consulta(self):

        criar_registro(
            registro_autorizado=True
        )

        def remover_registro():

            self.arquivo.unlink()

            raise FileNotFoundError(
                "Registro indisponivel"
            )

        with patch(
            "registro_instalacao.carregar_registro",
            side_effect=remover_registro
        ):

            self.assertEqual(
                consultar_estado_registro(),
                "INACESSIVEL"
            )

        self.assertFalse(
            self.arquivo.exists()
        )

    def test_consulta_preserva_registro(self):

        criar_registro(
            registro_autorizado=True
        )

        original = self.arquivo.read_bytes()

        modificacao = (
            self.arquivo.stat().st_mtime_ns
        )

        self.assertEqual(
            consultar_estado_registro(),
            "VALIDO"
        )

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )

        self.assertEqual(
            self.arquivo.stat().st_mtime_ns,
            modificacao
        )

    def test_consulta_nao_cria_registro(self):

        self.assertFalse(
            self.arquivo.parent.exists()
        )

        self.assertEqual(
            consultar_estado_registro(),
            "AUSENTE"
        )

        self.assertFalse(
            self.arquivo.exists()
        )

        self.assertFalse(
            self.arquivo.parent.exists()
        )

if __name__ == "__main__":

    unittest.main()