import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import (
    gerar_chave,
    criptografar_texto,
    descriptografar_texto
)

from armazenamento_chave import (
    proteger_chave,
    chave_esta_protegida,
    recuperar_chave
)

from gerenciar_chaves import (
    obter_caminho_chave,
    criar_chave_protegida,
    carregar_chave_protegida,
    validar_chave_protegida,
    consultar_estado_armazenamento
)


class TestIntegracaoChave(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA":
                    self.temporario.name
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

        self.projeto.mkdir(exist_ok=True)

        self.onedrive.mkdir(exist_ok=True)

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

        self.arquivo = obter_caminho_chave()


    def gravar_conteudo(self, conteudo):

        self.arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.arquivo.write_bytes(conteudo)


    def test_estado_ausente(self):

        self.assertEqual(
            consultar_estado_armazenamento(),
            "AUSENTE"
        )


    def test_criar_chave_protegida(self):

        resultado = criar_chave_protegida(inicializacao_autorizada=True)

        self.assertEqual(
            resultado,
            self.arquivo
        )

        self.assertTrue(
            self.arquivo.is_file()
        )


    def test_formato_protegido(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        conteudo = self.arquivo.read_bytes()

        self.assertTrue(
            chave_esta_protegida(conteudo)
        )


    def test_estado_dpapi(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        self.assertEqual(
            consultar_estado_armazenamento(),
            "DPAPI"
        )


    def test_estado_legado(self):

        self.gravar_conteudo(
            gerar_chave()
        )

        self.assertEqual(
            consultar_estado_armazenamento(),
            "LEGADO"
        )


    def test_estado_corrompido(self):

        self.gravar_conteudo(
            b"conteudo_invalido"
        )

        with self.assertRaises(ValueError):

            consultar_estado_armazenamento()


    def test_carregar_chave_protegida(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        chave = carregar_chave_protegida()

        self.assertIsInstance(
            chave,
            bytes
        )

        self.assertEqual(
            len(chave),
            44
        )


    def test_carregar_chave_ausente(self):

        with self.assertRaises(
            FileNotFoundError
        ):

            carregar_chave_protegida()


    def test_nao_criar_automaticamente(self):

        with self.assertRaises(
            FileNotFoundError
        ):

            carregar_chave_protegida()

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_rejeitar_chave_legada(self):

        self.gravar_conteudo(
            gerar_chave()
        )

        with self.assertRaises(ValueError):

            carregar_chave_protegida()


    def test_rejeitar_arquivo_vazio(self):

        self.gravar_conteudo(b"")

        with self.assertRaises(ValueError):

            carregar_chave_protegida()


    def test_rejeitar_arquivo_corrompido(self):

        self.gravar_conteudo(
            b"DPAPI1conteudo_invalido"
        )

        with self.assertRaises(ValueError):

            carregar_chave_protegida()


    def test_validar_chave_protegida(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        self.assertTrue(
            validar_chave_protegida()
        )


    def test_validar_chave_ausente(self):

        with self.assertRaises(
            FileNotFoundError
        ):

            validar_chave_protegida()


    def test_impedir_sobrescrita(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        with self.assertRaises(
            FileExistsError
        ):

            criar_chave_protegida(inicializacao_autorizada=True)


    def test_preservar_chave_existente(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        original = self.arquivo.read_bytes()

        with self.assertRaises(
            FileExistsError
        ):

            criar_chave_protegida(inicializacao_autorizada=True)

        self.assertEqual(
            self.arquivo.read_bytes(),
            original
        )


    def test_nao_sobrescrever_legado(self):

        chave = gerar_chave()

        self.gravar_conteudo(chave)

        with self.assertRaises(
            FileExistsError
        ):

            criar_chave_protegida(inicializacao_autorizada=True)

        self.assertEqual(
            self.arquivo.read_bytes(),
            chave
        )


    def test_persistencia_chave(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        primeira = carregar_chave_protegida()

        segunda = carregar_chave_protegida()

        self.assertEqual(
            primeira,
            segunda
        )


    def test_identidade_criptografica(self):

        original = gerar_chave()

        protegido = proteger_chave(
            original
        )

        self.gravar_conteudo(
            protegido
        )

        recuperada = carregar_chave_protegida()

        self.assertEqual(
            recuperada,
            original
        )


    def test_integracao_fernet(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        chave = carregar_chave_protegida()

        texto = "Informacao ficticia"

        criptografado = criptografar_texto(
            texto,
            chave
        )

        recuperada = carregar_chave_protegida()

        resultado = descriptografar_texto(
            criptografado,
            recuperada
        )

        self.assertEqual(
            resultado,
            texto
        )


    def test_falha_na_protecao(self):

        with patch(
            "gerenciar_chaves.proteger_chave",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(
                RuntimeError
            ):

                criar_chave_protegida(inicializacao_autorizada=True)

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_falha_validacao_inicial(self):

        with patch(
            "gerenciar_chaves.validar_protecao",
            return_value=False
        ):

            with self.assertRaises(
                RuntimeError
            ):

                criar_chave_protegida(inicializacao_autorizada=True)

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_falha_validacao_final(self):

        with patch(
            "gerenciar_chaves.carregar_chave_protegida",
            side_effect=ValueError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(ValueError):

                criar_chave_protegida(inicializacao_autorizada=True)

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_chave_final_diferente(self):

        with patch(
            "gerenciar_chaves.carregar_chave_protegida",
            return_value=gerar_chave()
        ):

            with self.assertRaises(
                RuntimeError
            ):

                criar_chave_protegida(inicializacao_autorizada=True)

        self.assertFalse(
            self.arquivo.exists()
        )


    def test_conteudo_diferente_chave(self):

        criar_chave_protegida(inicializacao_autorizada=True)

        conteudo = self.arquivo.read_bytes()

        chave = recuperar_chave(conteudo)

        self.assertNotEqual(
            conteudo,
            chave
        )


if __name__ == "__main__":

    unittest.main()
