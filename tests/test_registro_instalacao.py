
import os
import json
import unittest

from pathlib import Path
from uuid import uuid1
from tempfile import TemporaryDirectory
from unittest.mock import patch

from estado_instalacao import (
    obter_caminho_registro,
    consultar_estado_instalacao
)

from registro_instalacao import (
    gerar_registro,
    validar_registro,
    carregar_registro,
    criar_registro
)


class TestRegistroInstalacao(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        self.projeto = self.raiz / "projeto"

        self.local = self.raiz / "local"

        self.onedrive = self.raiz / "onedrive"

        self.projeto.mkdir()

        self.local.mkdir()

        self.onedrive.mkdir()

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

        self.arquivo = obter_caminho_registro()

        self.registro = gerar_registro()


    def test_gerar_registro(self):

        self.assertTrue(
            validar_registro(self.registro)
        )


    def test_identificadores_distintos(self):

        outro = gerar_registro()

        self.assertNotEqual(
            self.registro["id_instalacao"],
            outro["id_instalacao"]
        )


    def test_campos_registro(self):

        self.assertEqual(
            set(self.registro),
            {
                "versao",
                "sistema",
                "id_instalacao",
                "registrado_em"
            }
        )


    def test_formato_invalido(self):

        with self.assertRaises(ValueError):

            validar_registro([])


    def test_campo_ausente(self):

        del self.registro["sistema"]

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_campo_adicional(self):

        self.registro["extra"] = "teste"

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_versao_incorreta(self):

        self.registro["versao"] = 99

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_versao_booleana(self):

        self.registro["versao"] = True

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_sistema_incorreto(self):

        self.registro["sistema"] = "OutroSistema"

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_uuid_invalido(self):

        self.registro["id_instalacao"] = "abc123"

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_uuid_outra_versao(self):

        self.registro["id_instalacao"] = str(
            uuid1(node=0x010000000000)
        )

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_data_invalida(self):

        self.registro["registrado_em"] = "data"

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_data_sem_fuso(self):

        self.registro["registrado_em"] = (
            "2026-12-06T10:00:00"
        )

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_data_fora_utc(self):

        self.registro["registrado_em"] = (
            "2026-12-06T10:00:00-03:00"
        )

        with self.assertRaises(ValueError):

            validar_registro(self.registro)


    def test_criacao_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            criar_registro()

        self.assertFalse(
            self.arquivo.exists()
        )

        self.assertFalse(
            self.arquivo.parent.exists()
        )


    def test_autorizacao_numerica(self):

        with self.assertRaises(PermissionError):

            criar_registro(
                registro_autorizado=1
            )

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_criacao_autorizada(self):

        arquivo = criar_registro(
            registro_autorizado=True
        )

        self.assertEqual(
            arquivo,
            self.arquivo
        )

        self.assertTrue(
            arquivo.is_file()
        )


    def test_carregar_registro(self):

        criar_registro(
            registro_autorizado=True
        )

        registro = carregar_registro()

        self.assertTrue(
            validar_registro(registro)
        )

        conteudo = json.loads(
            self.arquivo.read_text(
                encoding="utf-8"
            )
        )

        self.assertEqual(
            registro,
            conteudo
        )


    def test_registro_inexistente(self):

        with self.assertRaises(FileNotFoundError):

            carregar_registro()


    def test_registro_corrompido(self):

        self.arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.arquivo.write_text(
            "JSON invalido",
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):

            carregar_registro()

        self.assertTrue(
            self.arquivo.is_file()
        )


    def test_sobrescrita_bloqueada(self):

        criar_registro(
            registro_autorizado=True
        )

        original = self.arquivo.read_bytes()

        with self.assertRaises(FileExistsError):

            criar_registro(
                registro_autorizado=True
            )

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )


    def test_falha_gravacao(self):

        with patch(
            "registro_instalacao.os.fsync",
            side_effect=OSError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(OSError):

                criar_registro(
                    registro_autorizado=True
                )

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_falha_validacao_final(self):

        with patch(
            "registro_instalacao.carregar_registro",
            return_value={}
        ):

            with self.assertRaises(RuntimeError):

                criar_registro(
                    registro_autorizado=True
                )

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_integracao_diagnostico(self):

        self.assertEqual(
            consultar_estado_instalacao(),
            "SEM_EVIDENCIAS"
        )

        criar_registro(
            registro_autorizado=True
        )

        self.assertEqual(
            consultar_estado_instalacao(),
            "INSTALACAO_EXISTENTE"
        )


if __name__ == "__main__":

    unittest.main()

