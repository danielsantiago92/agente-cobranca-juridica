import os
import unittest

from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout

from criptografia import gerar_chave

from gerenciar_chaves import (
    obter_caminho_chave
)

from armazenamento_chave import (
    proteger_chave
)

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade
)

from migrar_chave import (
    main,
    verificar_estado_chave
)


class TestInterfaceMigracao(unittest.TestCase):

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

        self.chave = gerar_chave()

        self.senha = "SenhaFicticiaMigracao2026!"

        self.arquivo = obter_caminho_chave()

        self.arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.arquivo.write_bytes(
            self.chave
        )

        self.recuperacao = (
            self.raiz / "recuperacao.rec"
        )

        self.conteudo = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        self.recuperacao.write_bytes(
            self.conteudo
        )

        self.identidade = calcular_identidade(
            self.recuperacao
        )

    def executar_interface(
        self,
        confirmacao="MIGRAR"
    ):

        saida = StringIO()

        with patch(
            "builtins.input",
            side_effect=[
                str(self.recuperacao),
                self.identidade,
                confirmacao
            ]
        ), patch(
            "migrar_chave.getpass",
            return_value=self.senha
        ), redirect_stdout(saida):

            main()

        return saida.getvalue()

    def confirmar_original_preservado(self):

        self.assertEqual(
            self.arquivo.read_bytes(),
            self.chave
        )

        self.assertEqual(
            verificar_estado_chave(),
            "LEGADO"
        )

        self.assertEqual(
            list(
                self.arquivo.parent.glob(
                    "migracao_*.tmp"
                )
            ),
            []
        )

    def test_preparacao_com_sucesso(self):

        saida = self.executar_interface()

        self.assertIn(
            "Preparação concluída com sucesso.",
            saida
        )

        self.confirmar_original_preservado()

    def test_confirmacao_humana(self):

        saida = self.executar_interface()

        self.assertIn(
            "Confirmação humana recebida.",
            saida
        )

    def test_cancelamento(self):

        saida = self.executar_interface(
            "CANCELAR"
        )

        self.assertIn(
            "Operação cancelada.",
            saida
        )

        self.confirmar_original_preservado()

    def test_confirmacao_vazia(self):

        saida = self.executar_interface("")

        self.assertIn(
            "Operação cancelada.",
            saida
        )

        self.confirmar_original_preservado()

    def test_confirmacao_incorreta(self):

        saida = self.executar_interface(
            "migrar"
        )

        self.assertIn(
            "Operação cancelada.",
            saida
        )

        self.confirmar_original_preservado()

    def test_identidade_incorreta(self):

        self.identidade = "0" * 64

        with self.assertRaises(ValueError):

            self.executar_interface()

        self.confirmar_original_preservado()

    def test_identidade_invalida(self):

        self.identidade = "abc123"

        with self.assertRaises(ValueError):

            self.executar_interface()

        self.confirmar_original_preservado()

    def test_senha_incorreta(self):

        self.senha = "SenhaIncorretaTeste2026!"

        with self.assertRaises(ValueError):

            self.executar_interface()

        self.confirmar_original_preservado()

    def test_recuperacao_ausente(self):

        self.recuperacao.unlink()

        with self.assertRaises(FileNotFoundError):

            self.executar_interface()

        self.confirmar_original_preservado()

    def test_chave_ja_protegida(self):

        protegido = proteger_chave(
            self.chave
        )

        self.arquivo.write_bytes(
            protegido
        )

        saida = StringIO()

        with patch(
            "builtins.input"
        ) as entrada, patch(
            "migrar_chave.getpass"
        ) as senha, redirect_stdout(saida):

            main()

            entrada.assert_not_called()

            senha.assert_not_called()

        self.assertEqual(
            self.arquivo.read_bytes(),
            protegido
        )

    def test_migracao_definitiva_desativada(self):

        with patch(
            "migrar_chave.migrar_chave"
        ) as migracao:

            saida = self.executar_interface()

            migracao.assert_not_called()

        self.assertIn(
            "Migração definitiva ainda desativada.",
            saida
        )

        self.confirmar_original_preservado()

    def test_preservar_recuperacao(self):

        self.executar_interface()

        self.assertEqual(
            self.recuperacao.read_bytes(),
            self.conteudo
        )

    def test_nao_exibir_informacoes_sensiveis(self):

        saida = self.executar_interface()

        self.assertNotIn(
            self.senha,
            saida
        )

        self.assertNotIn(
            self.chave.decode(),
            saida
        )

        self.assertNotIn(
            self.identidade,
            saida
        )

    def test_falha_protecao_dpapi(self):

        with patch(
            "migrar_chave.validar_protecao",
            return_value=False
        ):

            with self.assertRaises(RuntimeError):

                self.executar_interface()

        self.confirmar_original_preservado()

    def test_chave_modificada_durante_confirmacao(self):

        outra_chave = gerar_chave()

        def simular_entrada(pergunta):

            if pergunta.startswith(
                "Caminho da recuperação"
            ):

                return str(self.recuperacao)

            if pergunta.startswith(
                "Identidade SHA-256"
            ):

                return self.identidade

            if pergunta.startswith(
                "Digite MIGRAR"
            ):

                self.arquivo.write_bytes(
                    outra_chave
                )

                return "MIGRAR"

            raise AssertionError(
                "Pergunta inesperada."
            )

        with patch(
            "builtins.input",
            side_effect=simular_entrada
        ), patch(
            "migrar_chave.getpass",
            return_value=self.senha
        ), patch(
            "migrar_chave.os.replace"
        ) as substituir, redirect_stdout(
            StringIO()
        ):

            with self.assertRaises(RuntimeError):

                main()

            substituir.assert_not_called()

        self.assertEqual(
            self.arquivo.read_bytes(),
            outra_chave
        )

    def executar_com_alteracao(self, alterar):

        def simular_entrada(pergunta):

            if pergunta.startswith(
                "Caminho da recuperação"
            ):

                return str(self.recuperacao)

            if pergunta.startswith(
                "Identidade SHA-256"
            ):

                return self.identidade

            if pergunta.startswith(
                "Digite MIGRAR"
            ):

                alterar()

                return "MIGRAR"

            raise AssertionError(
                "Pergunta inesperada."
            )

        with patch(
            "builtins.input",
            side_effect=simular_entrada
        ), patch(
            "migrar_chave.getpass",
            return_value=self.senha
        ), patch(
            "migrar_chave.os.replace"
        ) as substituir, redirect_stdout(
            StringIO()
        ):

            try:

                main()

            finally:

                substituir.assert_not_called()

    def test_recuperacao_alterada_durante_confirmacao(self):

        def alterar():

            conteudo = bytearray(
                self.recuperacao.read_bytes()
            )

            conteudo[-1] ^= 1

            self.recuperacao.write_bytes(
                bytes(conteudo)
            )

        with self.assertRaises(ValueError):

            self.executar_com_alteracao(
                alterar
            )

        self.confirmar_original_preservado()

    def test_recuperacao_excluida_durante_confirmacao(self):

        with self.assertRaises(FileNotFoundError):

            self.executar_com_alteracao(
                self.recuperacao.unlink
            )

        self.confirmar_original_preservado()

    def test_recuperacao_substituida_durante_confirmacao(self):

        outra_chave = gerar_chave()

        outro_conteudo = proteger_chave_recuperacao(
            outra_chave,
            self.senha
        )

        def alterar():

            self.recuperacao.write_bytes(
                outro_conteudo
            )

        with self.assertRaises(ValueError):

            self.executar_com_alteracao(
                alterar
            )

        self.confirmar_original_preservado()

    def test_revalidacao_com_sucesso(self):

        saida = self.executar_interface()

        self.assertIn(
            "Recuperação revalidada após confirmação.",
            saida
        )

        self.confirmar_original_preservado()

    def test_cancelamento_sem_revalidacao(self):

        with patch(
            "migrar_chave.validar_recuperacao_migracao",
            return_value=True
        ) as validar:

            saida = self.executar_interface(
                "CANCELAR"
            )

            validar.assert_called_once()

        self.assertIn(
            "Operação cancelada.",
            saida
        )

        self.confirmar_original_preservado()

    def test_execucao_definitiva(self):

        from armazenamento_chave import recuperar_chave
        from controle_inicializacao import (
            bloqueio_inicializacao_existe
        )

        with patch(
            "builtins.input",
            side_effect=[
                str(self.recuperacao),
                self.identidade,
                "MIGRAR"
            ]
        ), patch(
            "migrar_chave.getpass",
            return_value=self.senha
        ), redirect_stdout(StringIO()):

            main(executar=True)

        self.assertEqual(
            verificar_estado_chave(),
            "PROTEGIDA"
        )

        self.assertEqual(
            recuperar_chave(self.arquivo.read_bytes()),
            self.chave
        )

        self.assertFalse(
            bloqueio_inicializacao_existe()
        )

    def test_execucao_definitiva_cancelada(self):

        from controle_inicializacao import (
            bloqueio_inicializacao_existe
        )

        with patch(
            "builtins.input",
            side_effect=[
                str(self.recuperacao),
                self.identidade,
                "CANCELAR"
            ]
        ), patch(
            "migrar_chave.getpass",
            return_value=self.senha
        ), redirect_stdout(StringIO()):

            main(executar=True)

        self.confirmar_original_preservado()

        self.assertFalse(
            bloqueio_inicializacao_existe()
        )

    def test_execucao_com_bloqueio_existente(self):

        from controle_inicializacao import (
            obter_caminho_bloqueio
        )

        bloqueio = obter_caminho_bloqueio()

        bloqueio.write_text(
            "Bloqueio de teste",
            encoding="utf-8"
        )

        with patch(
            "builtins.input",
            side_effect=[
                str(self.recuperacao),
                self.identidade,
                "MIGRAR"
            ]
        ), patch(
            "migrar_chave.getpass",
            return_value=self.senha
        ), redirect_stdout(StringIO()):

            with self.assertRaises(PermissionError):

                main(executar=True)

        self.confirmar_original_preservado()

        self.assertTrue(bloqueio.exists())

    def test_falha_mantem_bloqueio(self):

        from controle_inicializacao import (
            bloqueio_inicializacao_existe
        )

        with patch(
            "builtins.input",
            side_effect=[
                str(self.recuperacao),
                self.identidade,
                "MIGRAR"
            ]
        ), patch(
            "migrar_chave.getpass",
            return_value=self.senha
        ), patch(
            "migrar_chave.os.replace",
            side_effect=OSError("Falha simulada")
        ), redirect_stdout(StringIO()):

            with self.assertRaises(OSError):

                main(executar=True)

        self.confirmar_original_preservado()

        self.assertTrue(
            bloqueio_inicializacao_existe()
        )


if __name__ == "__main__":

    unittest.main()
