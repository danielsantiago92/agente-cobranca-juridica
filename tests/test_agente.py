import unittest

from unittest.mock import Mock, patch

from agente import preparar_tarefas
from mensagens import validar_mensagem


class TestAgente(unittest.TestCase):

    def setUp(self):

        self.conexao = Mock()

        seguranca = patch(
            "agente.exigir_seguranca_operacional",
            return_value=True
        )

        seguranca.start()

        self.addCleanup(seguranca.stop)

    def criar_parcela(
        self, id_parcela=1, dias=20, permitida=True
    ):

        return {
            "id_parcela": id_parcela,
            "nome": "Cliente Teste",
            "numero_contrato": "CTR-TESTE",
            "saldo_centavos": 50000,
            "data_vencimento": "2026-11-01",
            "dias_atraso": dias,
            "cobranca_permitida": permitida
        }

    @patch("agente.consultar_status_cobranca")
    @patch("mensagens.consultar_ia")
    def test_gerar_tarefa(self, ia, status):

        ia.return_value = "CORDIAL"
        status.return_value = "SEM_REGISTRO"

        parcela = self.criar_parcela()

        tarefas = preparar_tarefas(
            self.conexao, [parcela]
        )

        self.assertEqual(len(tarefas), 1)

        self.assertEqual(
            tarefas[0]["status"],
            "AGUARDANDO_APROVACAO"
        )

        self.assertTrue(
            validar_mensagem(
                parcela, tarefas[0]["mensagem"]
            )
        )

    @patch("agente.consultar_status_cobranca")
    @patch("mensagens.consultar_ia")
    def test_cobranca_bloqueada(self, ia, status):

        parcela = self.criar_parcela(
            permitida=False
        )

        tarefas = preparar_tarefas(
            self.conexao, [parcela]
        )

        self.assertEqual(tarefas, [])

        ia.assert_not_called()
        status.assert_not_called()

    @patch("agente.consultar_status_cobranca")
    @patch("mensagens.consultar_ia")
    def test_evitar_duplicidade(self, ia, status):

        status.return_value = "PENDENTE"

        tarefas = preparar_tarefas(
            self.conexao,
            [self.criar_parcela()]
        )

        self.assertEqual(tarefas, [])

        ia.assert_not_called()

    @patch("agente.consultar_status_cobranca")
    @patch("mensagens.consultar_ia")
    def test_cache_integrado(self, ia, status):

        ia.return_value = "ACOLHEDORA"
        status.return_value = "SEM_REGISTRO"

        parcelas = [
            self.criar_parcela(
                id_parcela=i,
                dias=i
            )
            for i in range(1, 101)
        ]

        tarefas = preparar_tarefas(
            self.conexao, parcelas
        )

        self.assertEqual(len(tarefas), 100)
        self.assertEqual(ia.call_count, 3)

    @patch("agente.consultar_status_cobranca")
    @patch("mensagens.consultar_ia")
    def test_prioridade_e_ordenacao(self, ia, status):

        ia.return_value = "CORDIAL"
        status.return_value = "SEM_REGISTRO"

        parcelas = [
            self.criar_parcela(1, 3),
            self.criar_parcela(2, 45),
            self.criar_parcela(3, 10),
            self.criar_parcela(4, 20)
        ]

        tarefas = preparar_tarefas(
            self.conexao, parcelas
        )

        prioridades = [
            tarefa["prioridade"]
            for tarefa in tarefas
        ]

        self.assertEqual(
            prioridades,
            [
                "REVISAO_HUMANA",
                "ALTA",
                "MEDIA",
                "BAIXA"
            ]
        )

    @patch("agente.consultar_status_cobranca")
    @patch("mensagens.consultar_ia")
    def test_agente_com_falha_ia(self, ia, status):

        ia.side_effect = ValueError
        status.return_value = "SEM_REGISTRO"

        parcela = self.criar_parcela()

        tarefas = preparar_tarefas(
            self.conexao, [parcela]
        )

        self.assertEqual(len(tarefas), 1)

        self.assertTrue(
            validar_mensagem(
                parcela, tarefas[0]["mensagem"]
            )
        )


if __name__ == "__main__":
    unittest.main()

    