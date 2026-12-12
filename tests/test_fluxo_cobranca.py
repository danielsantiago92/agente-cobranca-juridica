import sqlite3
import unittest
from datetime import timezone
from datetime import date, timedelta
from unittest.mock import patch

from criar_tabelas import criar_estrutura
from financeiro import analisar_financeiro
from conformidade import analisar_conformidade
from agente import preparar_tarefas
from datetime import datetime
from comunicacao import preparar_comunicacoes
from comunicacao_manual import registrar_simulacao
from canais import alterar_canal
from criptografia import gerar_chave
from persistencia_protegida import preparar_gravacao
from clientes import consultar_clientes, atualizar_contatos
from auditoria import consultar_auditoria

from cobrancas import (
    criar_indice,
    salvar_tarefas,
    consultar_status_cobranca
)

from aprovacao import (
    aprovar_cobranca,
    listar_pendentes
)

from auditoria import criar_tabela_auditoria


class TestFluxoCobranca(unittest.TestCase):

    criptografia_ativa = False

    def setUp(self):

        self.conexao = sqlite3.connect(":memory:")

        self.addCleanup(self.conexao.close)

        self.conexao.row_factory = sqlite3.Row

        self.conexao.execute(
            "PRAGMA foreign_keys = ON"
        )

        criar_estrutura(self.conexao)
        criar_tabela_auditoria(self.conexao)
        criar_indice(self.conexao)

        for modulo in (
            "agente",
            "cobrancas",
            "aprovacao",
            "comunicacao",
            "comunicacao_manual",
            "canais"
        ):

            seguranca = patch(
                f"{modulo}.exigir_seguranca_operacional",
                return_value=True
            )

            seguranca.start()

            self.addCleanup(seguranca.stop)

        ia = patch(
            "mensagens.consultar_ia",
            return_value="CORDIAL"
        )

        ia.start()

        self.addCleanup(ia.stop)

        horario = patch(
            "envio.verificar_horario",
            return_value=(True, "Horário permitido.")
        )

        horario.start()

        self.addCleanup(horario.stop)

        if self.criptografia_ativa:

            self.chave = gerar_chave()

            for modulo in (
                "dados_protegidos",
                "persistencia_protegida"
            ):

                chave_mock = patch(
                    f"{modulo}.carregar_chave_mestra",
                    return_value=self.chave
                )

                chave_mock.start()
                self.addCleanup(chave_mock.stop)

            self.conexao.execute("""
                CREATE TABLE seguranca_dados (
                    id INTEGER PRIMARY KEY,
                    versao INTEGER NOT NULL
                )
            """)

            self.conexao.execute("""
                INSERT INTO seguranca_dados
                VALUES (1, 1)
            """)

        self.criar_dados()

    def criar_dados(self):

        hoje = date.today()

        inicio = (
            hoje - timedelta(days=60)
        ).isoformat()

        vencimento = (
            hoje - timedelta(days=20)
        ).isoformat()

        cliente = preparar_gravacao(
            self.conexao,
            {
                "nome": "Cliente Teste",
                "telefone": "21999999999",
                "email": "cliente@example.com"
            }
        )

        self.conexao.execute("""
            INSERT INTO clientes (
                id_cliente,
                nome,
                telefone,
                email,
                contato_verificado
            )
            VALUES (1, ?, ?, ?, 1)
        """, (
            cliente["nome"],
            cliente["telefone"],
            cliente["email"]
        ))

        self.conexao.execute("""
            INSERT INTO contratos (
                id_contrato,
                id_cliente,
                numero_contrato,
                data_inicio,
                valor_mensal_centavos,
                contrato_validado
            )
            VALUES (
                1, 1, 'CTR-TESTE', ?, 50000, 1
            )
        """, (inicio,))

        self.conexao.execute("""
            INSERT INTO parcelas (
                id_parcela,
                id_contrato,
                tipo_honorario,
                numero_parcela,
                valor_centavos,
                data_vencimento
            )
            VALUES (
                1, 1, 'MENSAL', 1, 50000, ?
            )
        """, (vencimento,))

        self.conexao.commit()

    def preparar_cobranca(self):

        parcelas = analisar_financeiro(
            self.conexao
        )

        parcelas = analisar_conformidade(
            parcelas
        )

        return preparar_tarefas(
            self.conexao,
            parcelas
        )

    def registrar_cobranca(self):

        tarefas = self.preparar_cobranca()

        quantidade = salvar_tarefas(
            self.conexao,
            tarefas
        )

        self.assertEqual(quantidade, 1)

        self.conexao.commit()

        pendentes = listar_pendentes(
            self.conexao
        )

        self.assertEqual(len(pendentes), 1)

        return pendentes[0]["id_cobranca"]

    def test_fluxo_completo_aprovacao(self):

        id_cobranca = self.registrar_cobranca()

        resultado = aprovar_cobranca(
            self.conexao,
            id_cobranca,
            "Administrador Teste"
        )

        self.conexao.commit()

        self.assertEqual(
            resultado,
            "Cobrança aprovada com sucesso!"
        )

        self.assertEqual(
            consultar_status_cobranca(
                self.conexao, 1
            ),
            "APROVADA"
        )

        evento = self.conexao.execute("""
            SELECT evento, responsavel
            FROM auditoria
            WHERE id_cobranca = ?
        """, (id_cobranca,)).fetchone()

        self.assertEqual(
            evento["evento"],
            "APROVACAO"
        )

        self.assertEqual(
            evento["responsavel"],
            "Administrador Teste"
        )

    def test_duplicidade(self):

        tarefas = self.preparar_cobranca()

        primeiro = salvar_tarefas(
            self.conexao, tarefas
        )

        segundo = salvar_tarefas(
            self.conexao, tarefas
        )

        self.assertEqual(primeiro, 1)
        self.assertEqual(segundo, 0)

        self.assertEqual(
            self.preparar_cobranca(),
            []
        )

    def test_cliente_bloqueado(self):

        self.conexao.execute("""
            UPDATE clientes
            SET cobranca_bloqueada = 1
            WHERE id_cliente = 1
        """)

        self.assertEqual(
            self.preparar_cobranca(),
            []
        )

    def test_pagamento_pendente(self):

        self.conexao.execute("""
            INSERT INTO pagamentos (
                id_parcela,
                valor_centavos,
                data_pagamento,
                forma_pagamento,
                status
            )
            VALUES (
                1, 50000, ?, 'PIX', 'PENDENTE'
            )
        """, (date.today().isoformat(),))

        self.assertEqual(
            self.preparar_cobranca(),
            []
        )

    def test_bloqueio_apos_registro(self):

        id_cobranca = self.registrar_cobranca()

        self.conexao.execute("""
            UPDATE parcelas
            SET contestada = 1
            WHERE id_parcela = 1
        """)

        aprovar_cobranca(
            self.conexao,
            id_cobranca,
            "Administrador Teste"
        )

        self.assertEqual(
            consultar_status_cobranca(
                self.conexao, 1
            ),
            "BLOQUEADA"
        )

    def test_saldo_alterado_antes_aprovacao(self):

        id_cobranca = self.registrar_cobranca()

        self.conexao.execute("""
            INSERT INTO pagamentos (
                id_parcela,
                valor_centavos,
                data_pagamento,
                forma_pagamento,
                status
            )
            VALUES (
                1, 10000, ?, 'PIX', 'CONFIRMADO'
            )
        """, (date.today().isoformat(),))

        aprovar_cobranca(
            self.conexao,
            id_cobranca,
            "Administrador Teste"
        )

        self.assertEqual(
            consultar_status_cobranca(
                self.conexao, 1
            ),
            "CANCELADA"
        )

    def aprovar_para_comunicacao(self):

        id_cobranca = self.registrar_cobranca()

        resultado = aprovar_cobranca(
            self.conexao,
            id_cobranca,
            "Administrador Teste"
        )

        self.assertEqual(
            resultado,
            "Cobrança aprovada com sucesso!"
        )

        self.conexao.commit()

        return id_cobranca

    def test_comunicacao_liberada(self):

        self.aprovar_para_comunicacao()

        registros = preparar_comunicacoes(
            self.conexao
        )

        self.assertEqual(len(registros), 1)

        self.assertTrue(
            registros[0]["comunicacao_permitida"]
        )

        self.assertIsNotNone(
            registros[0]["mensagem"]
        )

    def test_comunicacao_sem_aprovacao(self):

        self.registrar_cobranca()

        self.assertEqual(
            preparar_comunicacoes(self.conexao),
            []
        )

    def test_comunicacao_apos_pagamento(self):

        self.aprovar_para_comunicacao()

        self.conexao.execute("""
            INSERT INTO pagamentos (
                id_parcela,
                valor_centavos,
                data_pagamento,
                forma_pagamento,
                status
            )
            VALUES (
                1, 50000, ?, 'PIX', 'CONFIRMADO'
            )
        """, (date.today().isoformat(),))

        registros = preparar_comunicacoes(
            self.conexao
        )

        self.assertEqual(len(registros), 1)

        self.assertFalse(
            registros[0]["comunicacao_permitida"]
        )

        self.assertIsNone(
            registros[0]["mensagem"]
        )

    def test_comunicacao_mensagem_adulterada(self):

        id_cobranca = self.aprovar_para_comunicacao()

        protegido = preparar_gravacao(
            self.conexao,
            {"mensagem": "Mensagem adulterada"}
        )

        self.conexao.execute("""
            UPDATE cobrancas
            SET mensagem = ?
            WHERE id_cobranca = ?
        """, (
            protegido["mensagem"],
            id_cobranca
        ))

        registros = preparar_comunicacoes(
            self.conexao
        )

        self.assertFalse(
            registros[0]["comunicacao_permitida"]
        )

        self.assertIsNone(
            registros[0]["mensagem"]
        )

    def test_comunicacao_sem_telefone(self):

        self.aprovar_para_comunicacao()

        self.conexao.execute("""
            UPDATE clientes
            SET telefone = NULL
            WHERE id_cliente = 1
        """)

        registros = preparar_comunicacoes(
            self.conexao
        )

        self.assertFalse(
            registros[0]["comunicacao_permitida"]
        )

        self.assertIsNone(
            registros[0]["mensagem"]
        )

    def test_comunicacao_fora_horario(self):

        self.aprovar_para_comunicacao()

        with patch(
            "envio.verificar_horario",
            return_value=(
                False,
                "Fora do horário permitido."
            )
        ):

            registros = preparar_comunicacoes(
                self.conexao
            )

        self.assertFalse(
            registros[0]["comunicacao_permitida"]
        )

        self.assertIsNone(
            registros[0]["mensagem"]
        )

    def test_comunicacao_frequencia(self):

        self.aprovar_para_comunicacao()

        self.conexao.execute("""
            INSERT INTO parcelas (
                id_parcela,
                id_contrato,
                tipo_honorario,
                numero_parcela,
                valor_centavos,
                data_vencimento
            )
            VALUES (
                2, 1, 'MENSAL', 2, 50000, ?
            )
        """, (date.today().isoformat(),))

        data_envio = (
            datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1)
        ).isoformat()

        self.conexao.execute("""
            INSERT INTO cobrancas (
                id_parcela,
                canal,
                saldo_centavos,
                status,
                data_envio
            )
            VALUES (
                2, 'WHATSAPP', 50000, 'ENVIADA', ?
            )
        """, (data_envio,))

        registros = preparar_comunicacoes(
            self.conexao
        )

        self.assertFalse(
            registros[0]["comunicacao_permitida"]
        )

        self.assertEqual(
            registros[0]["motivo_comunicacao"],
            "Intervalo mínimo não atingido."
        )

        self.assertIsNone(
            registros[0]["mensagem"]
        )

    def test_simulacao_com_auditoria(self):

        id_cobranca = self.aprovar_para_comunicacao()

        resultado = registrar_simulacao(
            self.conexao,
            id_cobranca,
            "Administrador Teste"
        )

        self.assertEqual(
            resultado,
            "Simulação registrada com sucesso!"
        )

        evento = self.conexao.execute("""
            SELECT evento
            FROM auditoria
            WHERE id_cobranca = ?
            ORDER BY id_auditoria DESC
            LIMIT 1
        """, (id_cobranca,)).fetchone()

        self.assertEqual(
            evento["evento"],
            "SIMULACAO"
        )

        self.assertEqual(
            consultar_status_cobranca(
                self.conexao, 1
            ),
            "APROVADA"
        )

    def test_alterar_canal_apos_aprovacao(self):

        id_cobranca = self.aprovar_para_comunicacao()

        alterar_canal(
            self.conexao,
            id_cobranca,
            "EMAIL",
            "Administrador Teste"
        )

        registro = self.conexao.execute("""
            SELECT canal
            FROM cobrancas
            WHERE id_cobranca = ?
        """, (id_cobranca,)).fetchone()

        self.assertEqual(
            registro["canal"],
            "WHATSAPP"
        )

    def test_seguranca_canais(self):

        with patch(
            "canais.exigir_seguranca_operacional",
            side_effect=PermissionError
        ):

            with self.assertRaises(PermissionError):

                alterar_canal(
                    self.conexao,
                    1,
                    "EMAIL",
                    "Administrador Teste"
                )

class TestFluxoCobrancaCriptografado(TestFluxoCobranca):

    criptografia_ativa = True

    def test_armazenamento_protegido(self):

        id_cobranca = self.registrar_cobranca()

        cliente = self.conexao.execute("""
            SELECT nome, telefone, email
            FROM clientes
            WHERE id_cliente = 1
        """).fetchone()

        self.assertNotEqual(
            cliente["nome"],
            "Cliente Teste"
        )

        self.assertNotEqual(
            cliente["telefone"],
            "21999999999"
        )

        self.assertNotEqual(
            cliente["email"],
            "cliente@example.com"
        )

        cobranca = self.conexao.execute("""
            SELECT mensagem
            FROM cobrancas
            WHERE id_cobranca = ?
        """, (id_cobranca,)).fetchone()

        pendentes = listar_pendentes(
            self.conexao
        )

        self.assertNotEqual(
            cobranca["mensagem"],
            pendentes[0]["mensagem"]
        )

        self.assertIn(
            "Cliente",
            pendentes[0]["mensagem"]
        )

    def test_criptografia_adulterada(self):

        id_cobranca = self.aprovar_para_comunicacao()

        self.conexao.execute("""
            UPDATE cobrancas
            SET mensagem = 'CONTEUDO_INVALIDO'
            WHERE id_cobranca = ?
        """, (id_cobranca,))

        with self.assertRaises(ValueError):

            preparar_comunicacoes(self.conexao)

    def test_atualizar_contatos_protegidos(self):

        atualizar_contatos(
            self.conexao,
            1,
            "+5521988887777",
            "novo@example.com",
            True
        )

        cliente = self.conexao.execute("""
            SELECT telefone, email
            FROM clientes
            WHERE id_cliente = 1
        """).fetchone()

        self.assertNotEqual(
            cliente["telefone"],
            "+5521988887777"
        )

        self.assertNotEqual(
            cliente["email"],
            "novo@example.com"
        )

        recuperado = consultar_clientes(
            self.conexao
        )[0]

        self.assertEqual(
            recuperado["telefone"],
            "+5521988887777"
        )

        self.assertEqual(
            recuperado["email"],
            "novo@example.com"
        )

    def test_auditoria_recupera_nome(self):

        id_cobranca = self.aprovar_para_comunicacao()

        registros = consultar_auditoria(
            self.conexao
        )

        self.assertEqual(len(registros), 1)

        self.assertEqual(
            registros[0]["id_cobranca"],
            id_cobranca
        )

        self.assertEqual(
            registros[0]["nome"],
            "Cliente Teste"
        )

        self.assertEqual(
            registros[0]["evento"],
            "APROVACAO"
        )

        

if __name__ == "__main__":
    unittest.main()

    