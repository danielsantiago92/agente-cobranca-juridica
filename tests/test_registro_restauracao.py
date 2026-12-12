import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import gerar_chave

from gerenciar_chaves import (
    obter_caminho_chave,
    carregar_chave_protegida,
    consultar_estado_armazenamento
)

from estado_instalacao import (
    obter_caminho_registro
)

from registro_instalacao import (
    criar_registro,
    carregar_registro,
    validar_registro
)

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade
)

from restaurar_chave import (
    restaurar_chave
)


class TestRegistroRestauracao(unittest.TestCase):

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

        self.senha = "Senha-Ficticia-Teste-2026"

        self.arquivo = obter_caminho_chave()

        self.registro = obter_caminho_registro()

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

    def executar_restauracao(self):

        return restaurar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade
        )

    def confirmar_chave_ausente(self):

        self.assertFalse(
            self.arquivo.exists()
        )

        self.assertEqual(
            consultar_estado_armazenamento(),
            "AUSENTE"
        )

        self.assertEqual(
            self.recuperacao.read_bytes(),
            self.conteudo
        )

    def test_restauracao_cria_registro(self):

        self.assertFalse(
            self.registro.exists()
        )

        self.executar_restauracao()

        self.assertTrue(
            self.registro.is_file()
        )

        self.assertTrue(
            validar_registro(
                carregar_registro()
            )
        )

        self.assertEqual(
            consultar_estado_armazenamento(),
            "DPAPI"
        )

    def test_restauracao_preserva_registro(self):

        criar_registro(
            registro_autorizado=True
        )

        original = self.registro.read_bytes()

        self.executar_restauracao()

        self.assertEqual(
            self.registro.read_bytes(),
            original
        )

    def test_restauracao_preserva_identidade_chave(self):

        self.executar_restauracao()

        recuperada = carregar_chave_protegida()

        self.assertEqual(
            recuperada,
            self.chave
        )

    def test_registro_corrompido_bloqueia_restauracao(self):

        self.registro.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        original = b"Registro corrompido"

        self.registro.write_bytes(
            original
        )

        with self.assertRaises(ValueError):

            self.executar_restauracao()

        self.assertEqual(
            self.registro.read_bytes(),
            original
        )

        self.confirmar_chave_ausente()

    def test_falha_registro_bloqueia_restauracao(self):

        with patch(
            "restaurar_chave.garantir_registro_instalacao",
            side_effect=OSError(
                "Falha simulada no registro"
            )
        ):

            with self.assertRaises(OSError):

                self.executar_restauracao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_identidade_invalida_nao_cria_registro(self):

        self.identidade = "0" * 64

        with self.assertRaises(ValueError):

            self.executar_restauracao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_senha_incorreta_nao_cria_registro(self):

        self.senha = "Senha-Incorreta-Teste-2026"

        with self.assertRaises(ValueError):

            self.executar_restauracao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_falha_dpapi_nao_cria_registro(self):

        with patch(
            "restaurar_chave.proteger_chave",
            side_effect=RuntimeError(
                "Falha simulada na DPAPI"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.executar_restauracao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_chave_ausente()

    def test_falha_validacao_final_preserva_registro(self):

        with patch(
            "restaurar_chave.carregar_chave_protegida",
            side_effect=RuntimeError(
                "Falha simulada na validacao final"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.executar_restauracao()

        self.confirmar_chave_ausente()

        self.assertTrue(
            validar_registro(
                carregar_registro()
            )
        )

    def test_registro_existe_antes_gravacao(self):

        abrir_original = Path.open

        def abrir(caminho, *args, **kwargs):

            modo = (
                args[0]
                if args
                else kwargs.get("mode", "r")
            )

            if caminho == self.arquivo and modo == "xb":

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
            side_effect=abrir
        ) as operacao:

            self.executar_restauracao()

            operacao.assert_any_call(
                self.arquivo,
                "xb"
            )

        self.assertEqual(
            consultar_estado_armazenamento(),
            "DPAPI"
        )


if __name__ == "__main__":

    unittest.main()
