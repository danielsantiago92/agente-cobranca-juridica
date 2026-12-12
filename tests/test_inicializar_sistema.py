import os
import unittest
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from inicializar_sistema import (
    inicializar_sistema,
    validar_estrutura,
    TABELAS_OBRIGATORIAS
)

from banco_dados import (
    conectar,
    conectar_banco_existente
)

from gerenciar_chaves import (
    obter_caminho_chave,
    validar_chave_protegida
)

from registro_instalacao import (
    consultar_estado_registro
)

from controle_inicializacao import (
    obter_caminho_bloqueio
)

from diagnostico_seguranca import (
    diagnosticar_seguranca
)

from registro_instalacao import (
    consultar_versao_obrigatoria,
    obter_caminho_versao_obrigatoria
)

from persistencia_protegida import (
    consultar_versao_criptografia
)


class TestInicializarSistema(unittest.TestCase):

    def setUp(self):

        temporario = TemporaryDirectory()

        self.addCleanup(
            temporario.cleanup
        )

        self.pasta = Path(temporario.name)

        (self.pasta / "onedrive").mkdir()

        self.projeto = self.pasta / "projeto"

        self.projeto.mkdir()

        self.banco = (
            self.projeto
            / "dados"
            / "escritorio.db"
        )

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(
                    self.pasta / "local"
                ),
                "OneDrive": str(
                    self.pasta / "onedrive"
                )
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

        banco = patch(
            "banco_dados.CAMINHO_BANCO",
            self.banco
        )

        banco.start()

        self.addCleanup(
            banco.stop
        )

        self.chave = obter_caminho_chave()

        self.bloqueio = obter_caminho_bloqueio()

    def instalar(self):

        return inicializar_sistema(
            inicializacao_autorizada=True
        )

    def test_instalacao_completa(self):

        self.assertEqual(
            self.instalar(),
            "INSTALACAO_CONCLUIDA"
        )

        self.assertTrue(
            self.banco.is_file()
        )

        self.assertTrue(
            self.chave.is_file()
        )

        self.assertEqual(
            consultar_estado_registro(),
            "VALIDO"
        )

        self.assertFalse(
            self.bloqueio.exists()
        )

    def test_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            inicializar_sistema()

        self.assertFalse(self.banco.exists())

        self.assertFalse(self.chave.exists())

        self.assertFalse(self.bloqueio.exists())

    def test_autorizacao_invalida(self):

        for valor in (None, False, 1, "True"):

            with self.subTest(valor=valor):

                with self.assertRaises(PermissionError):

                    inicializar_sistema(
                        inicializacao_autorizada=valor
                    )

    def test_tabelas_obrigatorias(self):

        self.instalar()

        conexao = conectar_banco_existente()

        try:

            registros = conexao.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """).fetchall()

            tabelas = {
                registro["name"]
                for registro in registros
            }

            self.assertTrue(
                TABELAS_OBRIGATORIAS.issubset(
                    tabelas
                )
            )

            self.assertTrue(
                validar_estrutura(conexao)
            )

        finally:

            conexao.close()

    def test_chave_protegida(self):

        self.instalar()

        self.assertTrue(
            validar_chave_protegida()
        )

    def test_reinstalacao_bloqueada(self):

        self.instalar()

        with self.assertRaises(PermissionError):

            self.instalar()

    def test_preservar_banco_existente(self):

        self.banco.parent.mkdir(
            parents=True
        )

        self.banco.write_bytes(
            b"Banco anterior"
        )

        with self.assertRaises(PermissionError):

            self.instalar()

        self.assertEqual(
            self.banco.read_bytes(),
            b"Banco anterior"
        )

        self.assertFalse(
            self.chave.exists()
        )

    def test_bloqueio_anterior(self):

        self.bloqueio.parent.mkdir(
            parents=True
        )

        self.bloqueio.write_text(
            "Instalacao interrompida",
            encoding="utf-8"
        )

        with self.assertRaises(PermissionError):

            self.instalar()

        self.assertFalse(
            self.banco.exists()
        )

        self.assertFalse(
            self.chave.exists()
        )

        self.assertEqual(
            self.bloqueio.read_text(
                encoding="utf-8"
            ),
            "Instalacao interrompida"
        )

    def test_falha_criacao_estrutura(self):

        with patch(
            "inicializar_sistema.criar_estrutura",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.instalar()

        self.assertTrue(
            self.bloqueio.exists()
        )

        self.assertTrue(
            self.chave.exists()
        )

        self.assertEqual(
            consultar_estado_registro(),
            "VALIDO"
        )

    def test_falha_impede_nova_instalacao(self):

        with patch(
            "inicializar_sistema.criar_estrutura",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.instalar()

        with self.assertRaises(PermissionError):

            self.instalar()

    def test_diagnostico_apos_falha(self):

        with patch(
            "inicializar_sistema.criar_estrutura",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.instalar()

        self.assertEqual(
            diagnosticar_seguranca(),
            "INICIALIZACAO_BLOQUEADA"
        )

    
    def test_conexao_nao_cria_banco(self):

        with self.assertRaises(sqlite3.OperationalError):

            conexao = conectar()

            conexao.close()

        self.assertFalse(
            self.banco.exists()
        )

    def test_instalacao_com_criptografia(self):

        self.instalar()

        self.assertEqual(
            consultar_versao_obrigatoria(),
            1
        )

        self.assertTrue(
            obter_caminho_versao_obrigatoria().is_file()
        )

        conexao = conectar()

        try:

            self.assertEqual(
                consultar_versao_criptografia(conexao),
                1
            )

        finally:

            conexao.close()

    def test_retorno_ao_modo_legado_bloqueado(self):

        self.instalar()

        conexao = conectar_banco_existente()

        try:

            conexao.execute(
                "DROP TABLE seguranca_dados"
            )

            conexao.commit()

        finally:

            conexao.close()

        with self.assertRaises(PermissionError):

            conectar()

    def test_controle_externo_corrompido(self):

        self.instalar()

        arquivo = obter_caminho_versao_obrigatoria()

        arquivo.write_text(
            "{}",
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):

            conectar()

    def test_controle_externo_ausente(self):

        self.instalar()

        obter_caminho_versao_obrigatoria().unlink()

        with self.assertRaises(PermissionError):

            conectar()

    def test_banco_legado_sem_controle_externo(self):

        self.instalar()

        obter_caminho_versao_obrigatoria().unlink()

        conexao = conectar_banco_existente()

        try:

            conexao.execute(
                "DROP TABLE seguranca_dados"
            )

            conexao.commit()

        finally:

            conexao.close()

        with self.assertRaises(PermissionError):

            conectar()

if __name__ == "__main__":

    unittest.main()
