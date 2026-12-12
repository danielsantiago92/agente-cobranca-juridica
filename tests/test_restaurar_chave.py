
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

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from armazenamento_chave import (
    proteger_chave,
    chave_esta_protegida
)

from gerenciar_chaves import (
    obter_caminho_chave,
    carregar_chave_protegida,
    consultar_estado_armazenamento
)

from restaurar_chave import (
    carregar_recuperacao_validada,
    restaurar_chave
)

from identidade_recuperacao import (
    calcular_identidade
)


class TestRestaurarChave(unittest.TestCase):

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
                "LOCALAPPDATA": str(self.raiz)
            }
        )

        ambiente.start()

        self.addCleanup(
            ambiente.stop
        )

        self.chave = gerar_chave()

        self.senha = (
            "SenhaFicticiaRestauracao2026!"
        )

        self.destino = obter_caminho_chave()

        self.recuperacao = (
            self.raiz / "chave_recuperacao.rec"
        )

        self.identidade = "0" * 64


    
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

        return self.recuperacao


    def gravar_chave_existente(self, conteudo):

        self.destino.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.destino.write_bytes(
            conteudo
        )


    
    def test_carregar_copia_valida(self):

        self.preparar_recuperacao()

        chave = carregar_recuperacao_validada(
            self.recuperacao,
            self.senha,
            self.identidade
        )

        self.assertEqual(
            chave,
            self.chave
        )


    def test_copia_ausente(self):

        with self.assertRaises(
            FileNotFoundError
        ):

            carregar_recuperacao_validada(
                self.recuperacao,
                self.senha,
                self.identidade
            )


    def test_extensao_invalida(self):

        arquivo = self.raiz / "recuperacao.txt"

        arquivo.write_bytes(b"x" * 160)

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                arquivo,
                self.senha,
                self.identidade
            )


    def test_tamanho_invalido(self):

        self.recuperacao.write_bytes(
            b"invalido"
        )

        with self.assertRaises(ValueError):

            carregar_recuperacao_validada(
                self.recuperacao,
                self.senha,
                self.identidade
            )


    
    def test_senha_incorreta(self):

        self.preparar_recuperacao()

        with self.assertRaises(ValueError):

            restaurar_chave(
                self.recuperacao,
                "SenhaIncorretaRestauracao!",
                identidade_esperada=self.identidade
            )

        self.assertFalse(
            self.destino.exists()
        )

    def test_recuperacao_corrompida(self):

        self.preparar_recuperacao()

        conteudo = bytearray(
            self.recuperacao.read_bytes()
        )

        conteudo[40] ^= 1

        self.recuperacao.write_bytes(
            conteudo
        )

        with self.assertRaises(ValueError):

            restaurar_chave(
                 self.recuperacao,
                 self.senha,
                 identidade_esperada=self.identidade
            )

        self.assertFalse(
            self.destino.exists()
        )


    def test_restaurar_chave(self):

        self.preparar_recuperacao()

        resultado = restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

        self.assertEqual(
            resultado,
            self.destino
        )

        self.assertTrue(
            self.destino.is_file()
        )


    def test_formato_dpapi(self):

        self.preparar_recuperacao()

        restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

        self.assertTrue(
            chave_esta_protegida(
                self.destino.read_bytes()
            )
        )


    def test_estado_restaurado(self):

        self.preparar_recuperacao()

        restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

        self.assertEqual(
            consultar_estado_armazenamento(),
            "DPAPI"
        )


    def test_identidade_criptografica(self):

        self.preparar_recuperacao()

        restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

        recuperada = carregar_chave_protegida()

        self.assertEqual(
            recuperada,
            self.chave
        )


    def test_recuperar_dados_antigos(self):

        texto = "Informacao confidencial ficticia"

        criptografado = criptografar_texto(
            texto,
            self.chave
        )

        self.preparar_recuperacao()

        restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

        chave = carregar_chave_protegida()

        resultado = descriptografar_texto(
            criptografado,
            chave
        )

        self.assertEqual(
            resultado,
            texto
        )


    def test_preservar_copia_recuperacao(self):

        self.preparar_recuperacao()

        original = self.recuperacao.read_bytes()

        restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

        self.assertEqual(
            self.recuperacao.read_bytes(),
            original
        )


    def test_impedir_sobrescrita_dpapi(self):

        protegido = proteger_chave(
            gerar_chave()
        )

        self.gravar_chave_existente(
            protegido
        )

        with self.assertRaises(FileExistsError):

            restaurar_chave(
                self.recuperacao,
                self.senha,
                identidade_esperada=self.identidade
            )

        self.assertEqual(
            self.destino.read_bytes(),
            protegido
        )


    def test_impedir_sobrescrita_legado(self):

        original = gerar_chave()

        self.gravar_chave_existente(
            original
        )

        with self.assertRaises(FileExistsError):

            restaurar_chave(
                self.recuperacao,
                self.senha,
                identidade_esperada=self.identidade
            )

        self.assertEqual(
            self.destino.read_bytes(),
            original
        )


    def test_impedir_sobrescrita_corrompida(self):

        original = b"chave_corrompida"

        self.gravar_chave_existente(
            original
        )

        with self.assertRaises(FileExistsError):

            restaurar_chave(
                self.recuperacao,
                self.senha,
                identidade_esperada=self.identidade
            )

        self.assertEqual(
            self.destino.read_bytes(),
            original
        )


    def test_impedir_segunda_restauracao(self):

        self.preparar_recuperacao()

        restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

        original = self.destino.read_bytes()

        with self.assertRaises(FileExistsError):

            restaurar_chave(
                self.recuperacao,
                self.senha,
                identidade_esperada=self.identidade
            )

        self.assertEqual(
            self.destino.read_bytes(),
            original
        )


    def test_falha_na_protecao(self):

        self.preparar_recuperacao()

        with patch(
            "restaurar_chave.proteger_chave",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

                restaurar_chave(
                    self.recuperacao,
                    self.senha,
                    identidade_esperada=self.identidade
                )

        self.assertFalse(
            self.destino.exists()
        )


    def test_falha_validacao_inicial(self):

        self.preparar_recuperacao()

        with patch(
            "restaurar_chave.validar_protecao",
            return_value=False
        ):

            with self.assertRaises(RuntimeError):

                restaurar_chave(
                    self.recuperacao,
                    self.senha,
                    identidade_esperada=self.identidade
                )

        self.assertFalse(
            self.destino.exists()
        )


    def test_falha_na_gravacao(self):

        self.preparar_recuperacao()

        with patch(
            "restaurar_chave.os.fsync",
            side_effect=OSError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(OSError):

                restaurar_chave(
                    self.recuperacao,
                    self.senha,
                    identidade_esperada=self.identidade
                )

        self.assertFalse(
            self.destino.exists()
        )


    def test_falha_na_leitura_final(self):

        self.preparar_recuperacao()

        with patch(
            "restaurar_chave.carregar_chave_protegida",
            side_effect=ValueError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(ValueError):

                restaurar_chave(
                    self.recuperacao,
                    self.senha,
                    identidade_esperada=self.identidade
                )

        self.assertFalse(
            self.destino.exists()
        )


    def test_chave_final_diferente(self):

        self.preparar_recuperacao()

        with patch(
            "restaurar_chave.carregar_chave_protegida",
            return_value=gerar_chave()
        ):

            with self.assertRaises(RuntimeError):

                restaurar_chave(
                    self.recuperacao,
                    self.senha,
                    identidade_esperada=self.identidade
                )

        self.assertFalse(
            self.destino.exists()
        )


    def test_falha_validacao_final(self):

        self.preparar_recuperacao()

        with patch(
            "restaurar_chave.validar_protecao",
            side_effect=[True, False]
        ):

            with self.assertRaises(RuntimeError):

                restaurar_chave(
                    self.recuperacao,
                    self.senha,
                    identidade_esperada=self.identidade
                )

        self.assertFalse(
            self.destino.exists()
        )


    def test_preservar_recuperacao_apos_falha(self):

        self.preparar_recuperacao()

        original = self.recuperacao.read_bytes()

        with patch(
            "restaurar_chave.os.fsync",
            side_effect=OSError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(OSError):

                restaurar_chave(
                    self.recuperacao,
                    self.senha,
                    identidade_esperada=self.identidade
                )

        self.assertEqual(
            self.recuperacao.read_bytes(),
            original
        )


    def test_nao_gravar_chave_em_texto_claro(self):

        self.preparar_recuperacao()

        restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

        conteudo = self.destino.read_bytes()

        self.assertNotEqual(
            conteudo,
            self.chave
        )

        self.assertNotIn(
            self.chave,
            conteudo
        )


if __name__ == "__main__":

    unittest.main()
