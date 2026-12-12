import sqlite3
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from aplicar_migracao import executar_migracao

from aplicar_migracao import (
    substituir_arquivo_validado,
    calcular_hash
)

from contextlib import ExitStack


class TestAplicarMigracao(unittest.TestCase):

    def setUp(self):

        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)

        controle = patch(
            "aplicar_migracao.exigir_criptografia_permanente"
        )

        self.controle = controle.start()

        self.addCleanup(controle.stop)

        self.principal = Path(pasta.name) / "principal.db"
        self.candidato = Path(pasta.name) / "candidato.db"

        self.criar_banco(self.principal, False)
        self.criar_banco(self.candidato, True)

    def criar_banco(self, caminho, protegido):

        conexao = sqlite3.connect(caminho)

        try:

            conexao.execute("""
                CREATE TABLE clientes (
                    id INTEGER PRIMARY KEY
                )
            """)

            if protegido:

                conexao.execute("""
                    CREATE TABLE seguranca_dados (
                        id INTEGER PRIMARY KEY,
                        versao INTEGER
                    )
                """)

                conexao.execute("""
                    INSERT INTO seguranca_dados
                    VALUES (1, 1)
                """)

            conexao.commit()

        finally:

            conexao.close()

    def substituir(self):

        with patch("aplicar_migracao.validar_banco"):

            return substituir_arquivo_validado(
                self.principal,
                self.candidato
            )

    def test_substituicao(self):

        esperado = calcular_hash(self.candidato)

        self.assertTrue(self.substituir())

        self.assertEqual(
            calcular_hash(self.principal),
            esperado
        )

    def test_candidato_preservado(self):

        original = calcular_hash(self.candidato)

        self.substituir()

        self.assertEqual(
            calcular_hash(self.candidato),
            original
        )

    def test_falha_substituicao(self):

        original = calcular_hash(self.principal)

        with patch(
            "aplicar_migracao.os.replace",
            side_effect=PermissionError("Bloqueado")
        ):

            with self.assertRaises(PermissionError):

                self.substituir()

        self.assertEqual(
            calcular_hash(self.principal),
            original
        )

    def test_candidato_inexistente(self):

        self.candidato.unlink()

        with self.assertRaises(FileNotFoundError):

            self.substituir()

    def test_mesmo_arquivo(self):

        with self.assertRaises(ValueError):

            substituir_arquivo_validado(
                self.principal,
                self.principal
            )

    def test_arquivo_auxiliar(self):

        original = calcular_hash(self.principal)

        auxiliar = Path(
            str(self.principal) + "-wal"
        )

        auxiliar.touch()

        with self.assertRaises(RuntimeError):

            self.substituir()

        self.assertEqual(
            calcular_hash(self.principal),
            original
        )

    def test_candidato_legado(self):

        self.candidato.unlink()

        self.criar_banco(self.candidato, False)

        original = calcular_hash(self.principal)

        with self.assertRaises(RuntimeError):

            self.substituir()

        self.assertEqual(
            calcular_hash(self.principal),
            original
        )

    def test_migracao_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            executar_migracao(
                self.candidato
            )

    def test_falha_backup_impede_substituicao(self):

        with patch(
            "aplicar_migracao.controlar_inicializacao"
        ), patch(
            "aplicar_migracao.validar_substituicao",
            return_value={
                "principal": self.principal,
                "candidato": self.candidato
            }
        ), patch(
            "aplicar_migracao.criar_backup_migracao",
            side_effect=RuntimeError("Falha no backup")
        ), patch(
            "aplicar_migracao.substituir_arquivo_validado"
        ) as substituir:

            with self.assertRaises(RuntimeError):

                executar_migracao(
                    self.candidato,
                    migracao_autorizada=True
                )

            substituir.assert_not_called()

        self.controle.assert_not_called()


    def test_falha_protecao_impede_substituicao(self):

        with patch(
            "aplicar_migracao.controlar_inicializacao"
        ), patch(
            "aplicar_migracao.validar_substituicao",
            return_value={
                "principal": self.principal,
                "candidato": self.candidato
            }
        ), patch(
            "aplicar_migracao.criar_backup_migracao",
            return_value=self.principal
        ), patch(
            "proteger_backup.proteger_backup",
            side_effect=RuntimeError("Falha na protecao")
        ), patch(
            "aplicar_migracao.substituir_arquivo_validado"
        ) as substituir:

            with self.assertRaises(RuntimeError):

                executar_migracao(
                    self.candidato,
                    migracao_autorizada=True
                )

            substituir.assert_not_called()

        self.controle.assert_not_called()

        
    def executar_com_recuperacao(self, recuperacao):

        with ExitStack() as pilha:

            mocks = {
                "aplicar_migracao.controlar_inicializacao": {},
                "aplicar_migracao.validar_substituicao": {
                    "return_value": {
                        "principal": self.principal,
                        "candidato": self.candidato
                    }
                },
                "aplicar_migracao.criar_backup_migracao": {
                    "return_value": self.principal
                },
                "proteger_backup.proteger_backup": {
                    "return_value": self.principal.with_suffix(".enc")
                },
                "proteger_backup.recuperar_backup_protegido": recuperacao,
                "aplicar_migracao.validar_banco": {},
                "aplicar_migracao.carregar_chave_mestra": {},
                "aplicar_migracao.validar_campos": {},
                "aplicar_migracao.validar_registros_completos": {},
                "aplicar_migracao.validar_estrutura_completa": {}
            }

            for caminho, configuracao in mocks.items():

                pilha.enter_context(
                    patch(caminho, **configuracao)
                )

            return executar_migracao(
                self.candidato,
                migracao_autorizada=True
            )

    def test_recuperacao_integrada_valida(self):

        esperado = calcular_hash(self.candidato)

        resultado = self.executar_com_recuperacao({
            "return_value": self.principal.read_bytes()
        })

        self.assertEqual(
            resultado["modo"],
            "MIGRACAO_CONCLUIDA"
        )

        self.assertEqual(
            calcular_hash(self.principal),
            esperado
        )

        self.assertEqual(
            resultado["versao_criptografia"],
            1
        )

        self.controle.assert_called_once_with(
            operacao_autorizada=True
        )


    def test_falha_recuperacao_impede_substituicao(self):

        original = calcular_hash(self.principal)

        with self.assertRaisesRegex(
            RuntimeError,
            "Falha na recuperacao"
        ):

            self.executar_com_recuperacao({
                "side_effect": RuntimeError(
                    "Falha na recuperacao"
                )
            })

        self.assertEqual(
            calcular_hash(self.principal),
            original
        )

        self.controle.assert_not_called()


    def test_backup_divergente_impede_substituicao(self):

        original = calcular_hash(self.principal)

        with self.assertRaisesRegex(
            RuntimeError,
            "Backup de emergencia divergente"
        ):

            self.executar_com_recuperacao({
                "return_value": self.candidato.read_bytes()
            })

        self.assertEqual(
            calcular_hash(self.principal),
            original
        )

        self.controle.assert_not_called()



    def test_hash_principal_divergente(self):

        original = calcular_hash(self.principal)

        with self.assertRaisesRegex(
            RuntimeError,
            "Banco principal alterado apos validacao"
        ):

            substituir_arquivo_validado(
                self.principal,
                self.candidato,
                hash_original_esperado="0" * 64
            )

        self.assertEqual(
            calcular_hash(self.principal),
            original
        )

    def test_hash_candidato_divergente(self):

        original = calcular_hash(self.principal)

        with self.assertRaisesRegex(
            RuntimeError,
            "Candidato alterado apos validacao"
        ):

            substituir_arquivo_validado(
                self.principal,
                self.candidato,
                hash_candidato_esperado="0" * 64
            )

        self.assertEqual(
            calcular_hash(self.principal),
            original
        )


    
if __name__ == "__main__":

    unittest.main()

    