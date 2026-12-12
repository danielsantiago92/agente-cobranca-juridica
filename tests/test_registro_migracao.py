import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import gerar_chave

from gerenciar_chaves import (
    obter_caminho_chave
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

from migrar_chave import (
    migrar_chave,
    verificar_estado_chave
)

from armazenamento_chave import (
    recuperar_chave
)


class TestRegistroMigracao(unittest.TestCase):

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

        self.arquivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.arquivo.write_bytes(
            self.chave
        )

        self.registro = obter_caminho_registro()

        self.recuperacao = (
            self.raiz / "recuperacao.rec"
        )

        self.recuperacao.write_bytes(
            proteger_chave_recuperacao(
                self.chave,
                self.senha
            )
        )

        self.identidade = calcular_identidade(
            self.recuperacao
        )

    
    def executar_migracao(self):

     return migrar_chave(
        self.recuperacao,
        self.senha,
        identidade_esperada=self.identidade,
        chave_esperada=self.chave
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
            list(
                self.arquivo.parent.glob(
                    "migracao_*.tmp"
                )
            ),
            []
        )

    def test_migracao_cria_registro(self):

        self.assertFalse(
            self.registro.exists()
        )

        self.executar_migracao()

        self.assertTrue(
            self.registro.is_file()
        )

        self.assertTrue(
            validar_registro(
                carregar_registro()
            )
        )

        self.assertEqual(
            verificar_estado_chave(),
            "PROTEGIDA"
        )

    def test_migracao_preserva_registro_existente(self):

        criar_registro(
            registro_autorizado=True
        )

        original = self.registro.read_bytes()

        self.executar_migracao()

        self.assertEqual(
            self.registro.read_bytes(),
            original
        )

    def test_migracao_preserva_identidade_chave(self):

        self.executar_migracao()

        recuperada = recuperar_chave(
            self.arquivo.read_bytes()
        )

        self.assertEqual(
            recuperada,
            self.chave
        )

    def test_registro_corrompido_bloqueia_migracao(self):

        original = b"Registro corrompido"

        self.registro.write_bytes(
            original
        )

        with patch(
            "migrar_chave.os.replace"
        ) as substituir:

            with self.assertRaises(ValueError):

                self.executar_migracao()

            substituir.assert_not_called()

        self.assertEqual(
            self.registro.read_bytes(),
            original
        )

        self.confirmar_original_preservado()

    def test_falha_registro_bloqueia_substituicao(self):

        with patch(
            "migrar_chave.garantir_registro_instalacao",
            side_effect=OSError(
                "Falha simulada no registro"
            )
        ), patch(
            "migrar_chave.os.replace"
        ) as substituir:

            with self.assertRaises(OSError):

                self.executar_migracao()

            substituir.assert_not_called()

        self.confirmar_original_preservado()

        self.assertFalse(
            self.registro.exists()
        )

    def test_falha_substituicao_preserva_registro(self):

        with patch(
            "migrar_chave.os.replace",
            side_effect=OSError(
                "Falha simulada na substituicao"
            )
        ):

            with self.assertRaises(OSError):

                self.executar_migracao()

        self.confirmar_original_preservado()

        self.assertTrue(
            validar_registro(
                carregar_registro()
            )
        )

    def test_recuperacao_invalida_nao_cria_registro(self):

        self.identidade = "0" * 64

        with self.assertRaises(ValueError):

            self.executar_migracao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_original_preservado()

    def test_falha_dpapi_nao_cria_registro(self):

        with patch(
            "migrar_chave.proteger_chave",
            side_effect=RuntimeError(
                "Falha simulada na DPAPI"
            )
        ):

            with self.assertRaises(RuntimeError):

                self.executar_migracao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_original_preservado()

    def test_temporario_invalido_nao_cria_registro(self):

        with patch(
            "migrar_chave.validar_protecao",
            side_effect=[True, False]
        ):

            with self.assertRaises(RuntimeError):

                self.executar_migracao()

        self.assertFalse(
            self.registro.exists()
        )

        self.confirmar_original_preservado()

    def test_registro_existe_antes_substituicao(self):

        substituir_original = os.replace

        def substituir(origem, destino):

            self.assertTrue(
                self.registro.is_file()
            )

            self.assertTrue(
                validar_registro(
                    carregar_registro()
                )
            )

            return substituir_original(
                origem,
                destino
            )

        with patch(
            "migrar_chave.os.replace",
            side_effect=substituir
        ) as operacao:

            self.executar_migracao()

            operacao.assert_called_once()

        self.assertEqual(
            verificar_estado_chave(),
            "PROTEGIDA"
        )


if __name__ == "__main__":

    unittest.main()
