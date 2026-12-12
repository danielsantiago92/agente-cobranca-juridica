import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import gerar_chave

from gerenciar_chaves import (
    obter_caminho_chave
)

from armazenamento_chave import (
    recuperar_chave
)

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade
)

from estado_instalacao import (
    obter_caminho_registro
)

from registro_instalacao import (
    garantir_registro_instalacao
)

from migrar_chave import (
    migrar_chave,
    verificar_estado_chave
)


class TestVinculacaoMigracao(unittest.TestCase):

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

        self.outra_chave = gerar_chave()

        self.senha = (
            "SenhaFicticiaDeTeste123!"
        )

        self.arquivo = obter_caminho_chave()

        self.arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.arquivo.write_bytes(
            self.chave
        )

        self.registro = (
            obter_caminho_registro()
        )

        self.recuperacao = (
            self.raiz / "recuperacao.rec"
        )

        self.conteudo = (
            proteger_chave_recuperacao(
                self.chave,
                self.senha
            )
        )

        self.recuperacao.write_bytes(
            self.conteudo
        )

        self.identidade = calcular_identidade(
            self.recuperacao
        )

    def executar_migracao(
        self,
        chave_esperada
    ):

        return migrar_chave(
            self.recuperacao,
            self.senha,
            identidade_esperada=self.identidade,
            chave_esperada=chave_esperada
        )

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
            self.recuperacao.read_bytes(),
            self.conteudo
        )

        self.assertEqual(
            list(
                self.arquivo.parent.glob(
                    "migracao_*.tmp"
                )
            ),
            []
        )

    def test_chave_esperada_correta(self):

        resultado = self.executar_migracao(
            self.chave
        )

        self.assertEqual(
            resultado,
            self.arquivo
        )

        self.assertEqual(
            verificar_estado_chave(),
            "PROTEGIDA"
        )

    def test_preservar_identidade_criptografica(self):

        self.executar_migracao(
            self.chave
        )

        recuperada = recuperar_chave(
            self.arquivo.read_bytes()
        )

        self.assertEqual(
            recuperada,
            self.chave
        )

    def test_chave_esperada_diferente(self):

        with self.assertRaises(RuntimeError):

            self.executar_migracao(
                self.outra_chave
            )

        self.confirmar_original_preservado()

    def test_chave_esperada_invalida(self):

        with self.assertRaises(ValueError):

            self.executar_migracao(
                b"Chave invalida"
            )

        self.confirmar_original_preservado()

    def test_chave_esperada_ausente(self):

        with self.assertRaises(TypeError):

            migrar_chave(
                self.recuperacao,
                self.senha,
                identidade_esperada=self.identidade
            )

        self.confirmar_original_preservado()

    def test_divergencia_impede_validar_recuperacao(self):

        with patch(
            "migrar_chave.validar_recuperacao_migracao"
        ) as validar:

            with self.assertRaises(RuntimeError):

                self.executar_migracao(
                    self.outra_chave
                )

            validar.assert_not_called()

        self.confirmar_original_preservado()

    def test_divergencia_impede_protecao(self):

        with patch(
            "migrar_chave.proteger_chave"
        ) as proteger:

            with self.assertRaises(RuntimeError):

                self.executar_migracao(
                    self.outra_chave
                )

            proteger.assert_not_called()

        self.confirmar_original_preservado()

    def test_divergencia_impede_registro(self):

        with patch(
            "migrar_chave.garantir_registro_instalacao"
        ) as registrar:

            with self.assertRaises(RuntimeError):

                self.executar_migracao(
                    self.outra_chave
                )

            registrar.assert_not_called()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_original_preservado()

    def test_divergencia_impede_substituicao(self):

        with patch(
            "migrar_chave.os.replace"
        ) as substituir:

            with self.assertRaises(RuntimeError):

                self.executar_migracao(
                    self.outra_chave
                )

            substituir.assert_not_called()

        self.confirmar_original_preservado()

    def test_alteracao_durante_migracao(self):

        def simular_alteracao(*args, **kwargs):

            resultado = garantir_registro_instalacao(
                *args,
                **kwargs
            )

            self.arquivo.write_bytes(
                self.outra_chave
            )

            return resultado

        with patch(
            "migrar_chave.garantir_registro_instalacao",
            side_effect=simular_alteracao
        ):

            with patch(
                "migrar_chave.os.replace"
            ) as substituir:

                with self.assertRaises(RuntimeError):

                    self.executar_migracao(
                        self.chave
                    )

                substituir.assert_not_called()

        self.assertEqual(
            self.arquivo.read_bytes(),
            self.outra_chave
        )

        self.assertEqual(
            verificar_estado_chave(),
            "LEGADO"
        )

        self.assertTrue(
            self.registro.is_file()
        )

        self.assertEqual(
            self.recuperacao.read_bytes(),
            self.conteudo
        )

        self.assertEqual(
            list(
                self.arquivo.parent.glob(
                    "migracao_*.tmp"
                )
            ),
            []
        )


if __name__ == "__main__":

    unittest.main()
