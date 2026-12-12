import os
import io
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout

from criptografia import gerar_chave

from gerenciar_chaves import (
    obter_caminho_chave,
    criar_chave_protegida,
    carregar_chave_protegida,
    consultar_estado_armazenamento
)

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from restaurar_chave import main

from identidade_recuperacao import (
    calcular_identidade
)

class TestInterfaceRestauracao(unittest.TestCase):

    def setUp(self):

        self.identidade = "0" * 64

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
                    self.raiz / "Local"
                )
            }
        )

        ambiente.start()


        self.projeto = (
            Path(os.environ["LOCALAPPDATA"])
            / "projeto"
        )

        self.onedrive = (
            Path(os.environ["LOCALAPPDATA"])
            / "onedrive"
        )

        self.projeto.mkdir(
          parents=True,
          exist_ok=True
        )

        self.onedrive.mkdir(
          parents=True,
          exist_ok=True
        )

        ambiente_onedrive = patch.dict(
            os.environ,
            {
                "OneDrive": str(self.onedrive)
            }
        )

        ambiente_onedrive.start()

        self.addCleanup(
            ambiente_onedrive.stop
        )

        projeto = patch(
            "estado_instalacao.PASTA_PROJETO",
            self.projeto
        )

        projeto.start()

        self.addCleanup(
            projeto.stop
        )


        self.addCleanup(
            ambiente.stop
        )

        self.chave = gerar_chave()

        self.senha = (
            "SenhaFicticiaInterface2026!"
        )

        self.recuperacao = (
            self.raiz / "recuperacao.rec"
        )

        self.destino = obter_caminho_chave()


    def preparar_recuperacao(self):

        conteudo = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        self.recuperacao.write_bytes(
            conteudo
        )

        self.identidade = calcular_identidade(
        self.recuperacao
        )


    def executar_interface(
        self,
        confirmacao="RESTAURAR",
        senha=None
    ):

        if senha is None:

            senha = self.senha

        saida = io.StringIO()

        with patch(
             "builtins.input",
              side_effect=[
                str(self.recuperacao),
                self.identidade,
                confirmacao
                ]
            ):

            with patch(
                "restaurar_chave.getpass",
                return_value=senha
            ):

                with redirect_stdout(saida):

                    main()

        return saida.getvalue()


    def test_bloquear_chave_existente(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        original = self.destino.read_bytes()

        saida = io.StringIO()

        with redirect_stdout(saida):

            main()

        self.assertIn(
            "Restauração bloqueada",
            saida.getvalue()
        )

        self.assertEqual(
            self.destino.read_bytes(),
            original
        )


    def test_nao_solicitar_senha_com_chave_existente(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        with patch(
            "restaurar_chave.getpass"
        ) as solicitar_senha:

            with patch(
                "builtins.input"
            ) as solicitar_caminho:

                with redirect_stdout(io.StringIO()):

                    main()

                solicitar_senha.assert_not_called()

                solicitar_caminho.assert_not_called()


    def test_cancelar_restauracao(self):

        self.preparar_recuperacao()

        saida = self.executar_interface(
            confirmacao="CANCELAR"
        )

        self.assertIn(
            "Operação cancelada",
            saida
        )

        self.assertFalse(
            self.destino.exists()
        )


    def test_confirmacao_invalida(self):

        self.preparar_recuperacao()

        self.executar_interface(
            confirmacao="SIM"
        )

        self.assertFalse(
            self.destino.exists()
        )


    def test_recuperacao_inexistente(self):

        with self.assertRaises(
            FileNotFoundError
        ):

            self.executar_interface()

        self.assertFalse(
            self.destino.exists()
        )


    def test_senha_incorreta(self):

        self.preparar_recuperacao()

        with self.assertRaises(ValueError):

            self.executar_interface(
                senha="SenhaIncorretaFicticia2026!"
            )

        self.assertFalse(
            self.destino.exists()
        )


    def test_restauracao_com_sucesso(self):

        self.preparar_recuperacao()

        saida = self.executar_interface()

        self.assertTrue(
            self.destino.is_file()
        )

        self.assertIn(
            "Restauração concluída com sucesso",
            saida
        )


    def test_estado_dpapi(self):

        self.preparar_recuperacao()

        self.executar_interface()

        self.assertEqual(
            consultar_estado_armazenamento(),
            "DPAPI"
        )


    def test_identidade_chave_restaurada(self):

        self.preparar_recuperacao()

        self.executar_interface()

        recuperada = carregar_chave_protegida()

        self.assertEqual(
            recuperada,
            self.chave
        )


    def test_nao_exibir_dados_sensiveis(self):

        self.preparar_recuperacao()

        saida = self.executar_interface()

        self.assertNotIn(
            self.senha,
            saida
        )

        self.assertNotIn(
            self.chave.decode("ascii"),
            saida
        )

    
    def test_identidade_incorreta(self):

        self.preparar_recuperacao()

        self.identidade = "0" * 64

        with self.assertRaises(ValueError):

            self.executar_interface()

        self.assertFalse(
            self.destino.exists()
        )


    
    def test_identidade_formato_invalido(self):

        self.preparar_recuperacao()

        self.identidade = "abc123"

        with self.assertRaises(ValueError):

            self.executar_interface()

        self.assertFalse(
            self.destino.exists()
        )
    


    def test_alteracao_durante_confirmacao(self):

        self.preparar_recuperacao()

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
                "Digite RESTAURAR"
            ):

                conteudo = bytearray(
                    self.recuperacao.read_bytes()
                )

                conteudo[-1] ^= 1

                self.recuperacao.write_bytes(
                    bytes(conteudo)
                )

                return "RESTAURAR"

            raise AssertionError(
                "Entrada inesperada."
            )

        with patch(
            "builtins.input",
            side_effect=simular_entrada
        ):

            with patch(
                "restaurar_chave.getpass",
                return_value=self.senha
            ):

                with self.assertRaises(ValueError):

                    main()

        self.assertFalse(
            self.destino.exists()
        )

    
    def test_identidade_maiuscula(self):

        self.preparar_recuperacao()

        self.identidade = (
            self.identidade.upper()
        )

        self.executar_interface()

        self.assertTrue(
            self.destino.is_file()
        )

        self.assertEqual(
            carregar_chave_protegida(),
            self.chave
        )


if __name__ == "__main__":

    unittest.main()

