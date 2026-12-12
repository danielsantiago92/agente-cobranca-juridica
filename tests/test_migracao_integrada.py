import sqlite3
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing, nullcontext
from unittest.mock import patch

from criptografia import gerar_chave
from criar_tabelas import criar_estrutura
from usuarios import criar_tabela_usuarios

from migrar_banco import migrar_campos

from aplicar_migracao import (
    executar_migracao,
    calcular_hash
)

from proteger_backup import recuperar_backup_protegido

from persistencia_protegida import (
    consultar_versao_criptografia,
    preparar_leitura
)


from registro_instalacao import (
    criar_registro,
    consultar_versao_obrigatoria
)



class TestMigracaoIntegrada(unittest.TestCase):

    def setUp(self):

        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)

        self.pasta = Path(pasta.name)

        registro = patch(
            "registro_instalacao.obter_caminho_registro",
            return_value=self.pasta / "instalacao.json"
        )

        registro.start()

        self.addCleanup(registro.stop)

        criar_registro(
            registro_autorizado=True
        )

        self.principal = self.pasta / "principal.db"

        self.candidato = self.pasta / "candidato.db"

        self.chave = gerar_chave()

        self.nome = "Cliente Integracao Teste"
        self.email = "integracao@example.com"
        self.telefone = "21999990000"
        self.mensagem = "Mensagem de cobranca teste."

        with closing(
            sqlite3.connect(self.principal)
        ) as conexao:

            conexao.row_factory = sqlite3.Row

            conexao.execute("PRAGMA foreign_keys = ON")

            criar_estrutura(conexao)
            criar_tabela_usuarios(conexao)

            conexao.execute("""
                INSERT INTO clientes (
                    nome, telefone, email
                )
                VALUES (?, ?, ?)
            """, (
                self.nome,
                self.telefone,
                self.email
            ))

            conexao.execute("""
                INSERT INTO contratos (
                    id_cliente,
                    numero_contrato,
                    data_inicio,
                    valor_inicial_centavos
                )
                VALUES (1, 'TESTE-001', '2026-01-01', 50000)
            """)

            conexao.execute("""
                INSERT INTO parcelas (
                    id_contrato,
                    tipo_honorario,
                    numero_parcela,
                    valor_centavos,
                    data_vencimento
                )
                VALUES (1, 'INICIAL', 1, 50000, '2026-02-01')
            """)

            conexao.execute("""
                INSERT INTO cobrancas (
                    id_parcela,
                    canal,
                    mensagem,
                    saldo_centavos
                )
                VALUES (1, 'EMAIL', ?, 50000)
            """, (self.mensagem,))

            conexao.commit()

            with closing(
                sqlite3.connect(self.candidato)
            ) as destino:

                destino.row_factory = sqlite3.Row

                conexao.backup(destino)

                migrar_campos(destino, self.chave)

                destino.commit()

    def executar(self, chave):

        with patch(
            "aplicar_migracao.CAMINHO_BANCO",
            self.principal
        ), patch(
            "aplicar_migracao.obter_pasta_migracao",
            return_value=self.pasta
        ), patch(
            "aplicar_migracao.carregar_chave_mestra",
            return_value=chave
        ), patch(
            "proteger_backup.carregar_chave_mestra",
            return_value=chave
        ), patch(
            "aplicar_migracao.controlar_inicializacao",
            return_value=nullcontext()
        ):

            return executar_migracao(
                self.candidato,
                migracao_autorizada=True
            )

    def test_migracao_completa(self):

        esperado = calcular_hash(self.candidato)

        resultado = self.executar(self.chave)

        self.assertEqual(
            consultar_versao_obrigatoria(),
            1
        )

        self.assertEqual(
            resultado["modo"],
            "MIGRACAO_CONCLUIDA"
        )

        self.assertEqual(
            calcular_hash(self.principal),
            esperado
        )

        self.assertTrue(
            resultado["backup_protegido"].is_file()
        )

        with closing(
            sqlite3.connect(self.principal)
        ) as conexao:

            conexao.row_factory = sqlite3.Row

            self.assertEqual(
                consultar_versao_criptografia(conexao),
                1
            )

            registro = conexao.execute("""
                SELECT nome, telefone, email
                FROM clientes
            """).fetchone()

            self.assertNotEqual(registro["nome"], self.nome)
            self.assertNotEqual(registro["email"], self.email)
            self.assertNotEqual(
                registro["telefone"], self.telefone
            )

            cobranca = conexao.execute("""
                SELECT mensagem, saldo_centavos
                FROM cobrancas
            """).fetchone()

            self.assertNotEqual(
                cobranca["mensagem"],
                self.mensagem
            )

            with patch(
                "persistencia_protegida.carregar_chave_mestra",
                return_value=self.chave
            ):

                cliente = preparar_leitura(
                    conexao, [registro]
                )[0]

                recuperada = preparar_leitura(
                    conexao, [cobranca]
                )[0]

            self.assertEqual(cliente["nome"], self.nome)
            self.assertEqual(cliente["email"], self.email)
            self.assertEqual(cliente["telefone"], self.telefone)

            self.assertEqual(
                recuperada["mensagem"],
                self.mensagem
            )

            self.assertEqual(
                recuperada["saldo_centavos"],
                50000
            )

        with patch(
            "proteger_backup.carregar_chave_mestra",
            return_value=self.chave
        ):

            dados = recuperar_backup_protegido(
                resultado["backup_protegido"]
            )

        self.assertEqual(
            dados,
            resultado["backup"].read_bytes()
        )

    def test_chave_incorreta_preserva_principal(self):

        original = calcular_hash(self.principal)

        with self.assertRaises((ValueError, RuntimeError)):

            self.executar(gerar_chave())

        self.assertEqual(
            calcular_hash(self.principal),
            original
        )

        self.assertEqual(
            consultar_versao_obrigatoria(),
            0
        )
        

if __name__ == "__main__":

    unittest.main()

    