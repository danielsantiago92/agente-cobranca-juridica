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
    chave_esta_protegida,
    recuperar_chave
)

from gerenciar_chaves import (
    obter_pasta_seguranca,
    obter_caminho_chave,
    chave_existe,
    criar_chave_mestra,
    carregar_chave_mestra,
    validar_chave_mestra
)


class TestGerenciarChaves(unittest.TestCase):

    
    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        self.projeto = self.raiz / "projeto"

        self.onedrive = self.raiz / "onedrive"

        self.projeto.mkdir()

        self.onedrive.mkdir()

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(self.raiz),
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



    def test_localappdata_ausente(self):

        with patch.dict(
            os.environ,
            {"LOCALAPPDATA": ""}
        ):

            with self.assertRaises(RuntimeError):

                obter_pasta_seguranca()


    def test_chave_inexistente(self):

        self.assertFalse(
            chave_existe()
        )


    def test_criar_chave(self):

        arquivo = criar_chave_mestra(inicializacao_autorizada=True)

        self.assertTrue(
            arquivo.is_file()
        )


    def test_chave_existe_apos_criacao(self):

        criar_chave_mestra(inicializacao_autorizada=True)

        self.assertTrue(
            chave_existe()
        )


 
    def test_tamanho_chave(self):

        arquivo = criar_chave_mestra(inicializacao_autorizada=True)

        chave = carregar_chave_mestra()

        self.assertEqual(
            len(chave),
            44
        )

        self.assertGreater(
            arquivo.stat().st_size,
            44
        )

        self.assertTrue(
            chave_esta_protegida(
                arquivo.read_bytes()
            )
        )

    
    def test_carregar_chave(self):

        arquivo = criar_chave_mestra(inicializacao_autorizada=True)

        chave = carregar_chave_mestra()

        conteudo = arquivo.read_bytes()

        self.assertIsInstance(
            chave,
            bytes
        )

        self.assertNotEqual(
            chave,
            conteudo
        )

        self.assertEqual(
            chave,
            recuperar_chave(conteudo)
        )


    def test_carregar_chave_inexistente(self):

        with self.assertRaises(
            FileNotFoundError
        ):

            carregar_chave_mestra()


    def test_nao_criar_automaticamente(self):

        with self.assertRaises(
            FileNotFoundError
        ):

            carregar_chave_mestra()

        self.assertFalse(
            chave_existe()
        )


    def test_impedir_sobrescrita(self):

        criar_chave_mestra(inicializacao_autorizada=True)

        with self.assertRaises(
            FileExistsError
        ):

            criar_chave_mestra(inicializacao_autorizada=True)


    def test_preservar_chave_original(self):

        criar_chave_mestra(inicializacao_autorizada=True)

        original = carregar_chave_mestra()

        with self.assertRaises(
            FileExistsError
        ):

            criar_chave_mestra(inicializacao_autorizada=True)

        atual = carregar_chave_mestra()

        self.assertEqual(
            original,
            atual
        )


    def test_chave_corrompida(self):

        arquivo = criar_chave_mestra(inicializacao_autorizada=True)

        arquivo.write_bytes(
            b"chave_corrompida"
        )

        with self.assertRaises(ValueError):

            carregar_chave_mestra()


    def test_chave_vazia(self):

        arquivo = criar_chave_mestra(inicializacao_autorizada=True)

        arquivo.write_bytes(b"")

        with self.assertRaises(ValueError):

            carregar_chave_mestra()


    def test_validar_chave(self):

        criar_chave_mestra(inicializacao_autorizada=True)

        self.assertTrue(
            validar_chave_mestra()
        )


    def test_validar_chave_inexistente(self):

        with self.assertRaises(
            FileNotFoundError
        ):

            validar_chave_mestra()


    def test_persistencia_chave(self):

        criar_chave_mestra(inicializacao_autorizada=True)

        primeira = carregar_chave_mestra()

        segunda = carregar_chave_mestra()

        self.assertEqual(
            primeira,
            segunda
        )


    def test_integracao_criptografia(self):

        criar_chave_mestra(inicializacao_autorizada=True)

        chave = carregar_chave_mestra()

        texto = "Honorarios ficticios"

        criptografado = criptografar_texto(
            texto,
            chave
        )

        chave_recuperada = (
            carregar_chave_mestra()
        )

        recuperado = descriptografar_texto(
            criptografado,
            chave_recuperada
        )

        self.assertEqual(
            texto,
            recuperado
        )




    def test_rejeitar_chave_legada(self):

        arquivo = obter_caminho_chave()

        arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        chave = gerar_chave()

        arquivo.write_bytes(chave)

        with self.assertRaises(ValueError):

            carregar_chave_mestra()

        self.assertEqual(
            arquivo.read_bytes(),
            chave
        )


    def test_rejeitar_dpapi_corrompida(self):

        arquivo = criar_chave_mestra(inicializacao_autorizada=True)

        arquivo.write_bytes(
            b"DPAPI1conteudo_corrompido"
        )

        with self.assertRaises(ValueError):

            carregar_chave_mestra()

    
    def test_obter_pasta_seguranca(self):

        esperado = (
            self.raiz
            / "AgenteCobrancaJuridica"
            / "seguranca"
        )

        self.assertEqual(
            obter_pasta_seguranca(),
            esperado
        )


    def test_obter_caminho_chave(self):

        esperado = (
            self.raiz
            / "AgenteCobrancaJuridica"
            / "seguranca"
            / "chave_mestra.key"
        )

        self.assertEqual(
            obter_caminho_chave(),
            esperado
        )


if __name__ == "__main__":

    unittest.main()

