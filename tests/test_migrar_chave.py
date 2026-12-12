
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

from gerenciar_chaves import (
    obter_caminho_chave
)

from armazenamento_chave import (
    proteger_chave,
    recuperar_chave,
    chave_esta_protegida
)

from exportar_chave import (
    obter_caminho_recuperacao
)

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from migrar_chave import (
    verificar_estado_chave,
    validar_copia_recuperacao,
    migrar_chave
)

from identidade_recuperacao import (
    calcular_identidade
)


class TestMigrarChave(unittest.TestCase):

    def setUp(self):

        self.temporario = TemporaryDirectory()

        self.addCleanup(
            self.temporario.cleanup
        )

        self.raiz = Path(
            self.temporario.name
        )

        self.onedrive = (
            self.raiz / "OneDrive"
        )

        self.onedrive.mkdir()

        ambiente = patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(
                    self.raiz / "AppData"
                ),

                "OneDrive": str(
                    self.onedrive
                )
            }
        )

        ambiente.start()

        self.addCleanup(
            ambiente.stop
        )

        self.senha = (
            "SenhaFicticiaMigracao2026!"
        )

        self.arquivo = obter_caminho_chave()

        arquivo = obter_caminho_chave()

        arquivo.parent.mkdir(
           parents=True,
           exist_ok=True
        )

        self.chave = gerar_chave()

        with self.arquivo.open("xb") as destino:

            destino.write(self.chave)

    
    
    def preparar_recuperacao(self):

        origem = obter_caminho_recuperacao()

        origem.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        conteudo = proteger_chave_recuperacao(
            self.chave,
            self.senha
        )

        origem.write_bytes(conteudo)

        download = (
            self.raiz / "download.rec"
        )

        download.write_bytes(conteudo)

        self.identidade = calcular_identidade(
            origem
        )

        return download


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


    def test_estado_legado(self):

        self.assertEqual(
            verificar_estado_chave(),
            "LEGADO"
        )


    def test_estado_protegido(self):

        self.arquivo.write_bytes(
            proteger_chave(self.chave)
        )

        self.assertEqual(
            verificar_estado_chave(),
            "PROTEGIDA"
        )


    def test_chave_ausente(self):

        self.arquivo.unlink()

        with self.assertRaises(
            FileNotFoundError
        ):

            verificar_estado_chave()


    def test_chave_corrompida(self):

        self.arquivo.write_bytes(
            b"chave_corrompida"
        )

        with self.assertRaises(ValueError):

            verificar_estado_chave()


    def test_copia_recuperacao_valida(self):

        download = self.preparar_recuperacao()

        self.assertTrue(
            validar_copia_recuperacao(
                download,
                self.senha,
                self.chave
            )
        )


    def test_copia_recuperacao_ausente(self):

        arquivo = (
            self.raiz / "inexistente.rec"
        )

        with self.assertRaises(
            FileNotFoundError
        ):

            validar_copia_recuperacao(
                arquivo,
                self.senha,
                self.chave
            )


    def test_copia_chave_diferente(self):

        download = self.preparar_recuperacao()

        outra_chave = gerar_chave()

        with self.assertRaises(RuntimeError):

            validar_copia_recuperacao(
                download,
                self.senha,
                outra_chave
            )


    def test_migracao_com_sucesso(self):

        download = self.preparar_recuperacao()

        resultado = migrar_chave(
            download,
            self.senha,
            identidade_esperada=self.identidade,
            chave_esperada=self.chave
          )

        self.assertEqual(
            resultado,
            self.arquivo
        )

        self.assertEqual(
            verificar_estado_chave(),
            "PROTEGIDA"
        )


    def test_conteudo_protegido(self):

        download = self.preparar_recuperacao()

        migrar_chave(
            download,
            self.senha,
            identidade_esperada=self.identidade,
            chave_esperada=self.chave
        )

        conteudo = self.arquivo.read_bytes()

        self.assertTrue(
            chave_esta_protegida(conteudo)
        )

        self.assertNotEqual(
            conteudo,
            self.chave
        )


    def test_preservar_identidade_chave(self):

        download = self.preparar_recuperacao()

        migrar_chave(
            download,
            self.senha,
            identidade_esperada=self.identidade,
            chave_esperada=self.chave
        )

        recuperada = recuperar_chave(
            self.arquivo.read_bytes()
        )

        self.assertEqual(
            recuperada,
            self.chave
        )


    def test_criptografia_apos_migracao(self):

        texto = "Informacao ficticia protegida"

        criptografado = criptografar_texto(
            texto,
            self.chave
        )

        download = self.preparar_recuperacao()

        migrar_chave(
            download,
            self.senha,
            identidade_esperada=self.identidade,
            chave_esperada=self.chave
        )

        recuperada = recuperar_chave(
            self.arquivo.read_bytes()
        )

        resultado = descriptografar_texto(
            criptografado,
            recuperada
        )

        self.assertEqual(
            resultado,
            texto
        )


    def test_impedir_segunda_migracao(self):

        download = self.preparar_recuperacao()

        migrar_chave(
            download,
            self.senha,
            identidade_esperada=self.identidade,
            chave_esperada=self.chave
        )

        protegido = self.arquivo.read_bytes()

        with self.assertRaises(RuntimeError):

            migrar_chave(
             download,
             self.senha,
             identidade_esperada=self.identidade,
             chave_esperada=self.chave
        )

        self.assertEqual(
            self.arquivo.read_bytes(),
            protegido
        )


    
    def test_senha_incorreta(self):

        download = self.preparar_recuperacao()

        with self.assertRaises(ValueError):

            migrar_chave(
                download,
                "SenhaIncorretaMigracao!",
                identidade_esperada=self.identidade,
                chave_esperada=self.chave
            )

        self.confirmar_original_preservado()


    def test_recuperacao_corrompida(self):

        download = self.preparar_recuperacao()

        download.write_bytes(
            b"conteudo_corrompido"
        )

        with self.assertRaises(ValueError):

            migrar_chave(
              download,
              self.senha,
             identidade_esperada=self.identidade,
             chave_esperada=self.chave
           )

        self.confirmar_original_preservado()


    def test_falha_na_protecao(self):

        download = self.preparar_recuperacao()

        with patch(
            "migrar_chave.proteger_chave",
            side_effect=RuntimeError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(RuntimeError):

             migrar_chave(
             download,
             self.senha,
             identidade_esperada=self.identidade,
             chave_esperada=self.chave
           )

        self.confirmar_original_preservado()


    def test_falha_validacao_inicial(self):

        download = self.preparar_recuperacao()

        with patch(
            "migrar_chave.validar_protecao",
            return_value=False
        ):

            with self.assertRaises(RuntimeError):

             migrar_chave(
              download,
              self.senha,
              identidade_esperada=self.identidade,
              chave_esperada=self.chave
            )

        self.confirmar_original_preservado()


    
    def test_falha_validacao_temporario(self):

        download = self.preparar_recuperacao()

        with patch(
            "migrar_chave.validar_protecao",
            side_effect=[True, False]
        ):

            with self.assertRaises(RuntimeError):

             migrar_chave(
              download,
              self.senha,
              identidade_esperada=self.identidade,
              chave_esperada=self.chave
            )

        self.confirmar_original_preservado()


    def test_falha_na_substituicao(self):

        download = self.preparar_recuperacao()

        with patch(
            "migrar_chave.os.replace",
            side_effect=PermissionError(
                "Falha simulada"
            )
        ):

            with self.assertRaises(PermissionError):

              migrar_chave(
                 download,
                 self.senha,
                 identidade_esperada=self.identidade,
                 chave_esperada=self.chave
                )

        self.confirmar_original_preservado()


    def test_limpeza_apos_sucesso(self):

        download = self.preparar_recuperacao()

        migrar_chave(
            download,
            self.senha,
            identidade_esperada=self.identidade,
            chave_esperada=self.chave
          )

        temporarios = list(
            self.arquivo.parent.glob(
                "migracao_*.tmp"
            )
        )

        self.assertEqual(
            temporarios,
            []
        )


    def test_preservar_copia_recuperacao(self):

        download = self.preparar_recuperacao()

        original = download.read_bytes()

        migrar_chave(
            download,
            self.senha,
            identidade_esperada=self.identidade,
            chave_esperada=self.chave
          )
        self.assertEqual(
            download.read_bytes(),
            original
        )


    def test_falha_validacao_final(self):

        download = self.preparar_recuperacao()

        with patch(
            "migrar_chave.validar_protecao",
            side_effect=[True, True, False]
        ):

            with self.assertRaises(RuntimeError):

                migrar_chave(
                 download,
                 self.senha,
                 identidade_esperada=self.identidade,
                 chave_esperada=self.chave
                )
        self.assertEqual(
            recuperar_chave(
                self.arquivo.read_bytes()
            ),
            self.chave
        )

        self.assertEqual(
            list(
                self.arquivo.parent.glob(
                    "migracao_*.tmp"
                )
            ),
            []
        )
    
    def test_migracao_sem_identidade(self):

        download = self.preparar_recuperacao()

        with self.assertRaises(TypeError):

            migrar_chave(
                download,
                self.senha
            )

        self.confirmar_original_preservado()

    def test_migracao_identidade_incorreta(self):

        download = self.preparar_recuperacao()

        with self.assertRaises(ValueError):

            migrar_chave(
                download,
                self.senha,
                identidade_esperada="0" * 64,
                chave_esperada=self.chave
            )

        self.confirmar_original_preservado()

    def test_identidade_incorreta_impede_protecao(self):

        download = self.preparar_recuperacao()

        with patch(
            "migrar_chave.proteger_chave"
        ) as proteger:

            with self.assertRaises(ValueError):

                migrar_chave(
                    download,
                    self.senha,
                    identidade_esperada="0" * 64,
                    chave_esperada=self.chave
                )

            proteger.assert_not_called()

        self.confirmar_original_preservado()

    def test_identidade_incorreta_impede_substituicao(self):

        download = self.preparar_recuperacao()

        with patch(
            "migrar_chave.os.replace"
        ) as substituir:

            with self.assertRaises(ValueError):

                migrar_chave(
                    download,
                    self.senha,
                    identidade_esperada="0" * 64,
                    chave_esperada=self.chave
                )

            substituir.assert_not_called()

        self.confirmar_original_preservado()


if __name__ == "__main__":

    unittest.main()

