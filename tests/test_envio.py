
import unittest

from envio import (
    validar_envio,
    validar_destinatario
)

from mensagens import montar_mensagem

class TestEnvio(unittest.TestCase):

    def setUp(self):

        self.parcela = {
            "nome": "Cliente Teste",
            "cancelada": 0,
            "cliente_ativo": 1,
            "contrato_ativo": 1,
            "contrato_validado": 1,
            "cobranca_bloqueada": 0,
            "contestada": 0,
            "contato_verificado": 1,
            "valor_centavos": 50000,
            "valor_pago": 0,
            "valor_pendente": 0,
            "valor_estornado": 0,
            "saldo_centavos": 50000,
            "dias_atraso": 10,
            "data_vencimento": "2026-11-21"
        }

        self.cobranca = {
            "status": "APROVADA",
            "aprovado_por": "Administrador Teste",
            "data_aprovacao": "2026-12-01",
            "saldo_centavos": 50000,
            "canal": "WHATSAPP",
            "telefone": "TELEFONE_FICTICIO",
            "email": "cliente@example.com",
            "mensagem": montar_mensagem(
                self.parcela,
                "CORDIAL"
            )
        }

    def test_envio_permitido(self):

        permitido, motivo = validar_envio(
            self.cobranca,
            self.parcela
        )

        self.assertTrue(permitido)

    def test_cobranca_nao_aprovada(self):

        self.cobranca["status"] = "PENDENTE"

        permitido, motivo = validar_envio(
            self.cobranca,
            self.parcela
        )

        self.assertFalse(permitido)

    def test_cliente_bloqueado(self):

        self.parcela["cobranca_bloqueada"] = 1

        permitido, motivo = validar_envio(
            self.cobranca,
            self.parcela
        )

        self.assertFalse(permitido)

    def test_pagamento_confirmado(self):

        self.parcela["valor_pago"] = 50000
        self.parcela["saldo_centavos"] = 0

        permitido, motivo = validar_envio(
            self.cobranca,
            self.parcela
        )

        self.assertFalse(permitido)

    def test_pagamento_pendente(self):

        self.parcela["valor_pendente"] = 50000

        permitido, motivo = validar_envio(
            self.cobranca,
            self.parcela
        )

        self.assertFalse(permitido)

    def test_saldo_alterado(self):

        self.parcela["valor_pago"] = 20000
        self.parcela["saldo_centavos"] = 30000

        permitido, motivo = validar_envio(
            self.cobranca,
            self.parcela
        )

        self.assertFalse(permitido)

        self.assertEqual(
            motivo,
            "Saldo devedor alterado."
        )

    def test_mensagem_alterada(self):

        self.cobranca["mensagem"] = (
            "Mensagem não autorizada."
        )

        permitido, motivo = validar_envio(
            self.cobranca,
            self.parcela
        )

        self.assertFalse(permitido)

    def test_telefone_ausente(self):

        self.cobranca["telefone"] = None

        permitido, motivo = validar_destinatario(
            self.cobranca
        )

        self.assertFalse(permitido)

    def test_telefone_preenchido(self):

        permitido, motivo = validar_destinatario(
            self.cobranca
        )

        self.assertTrue(permitido)

    def test_email_ausente(self):

        self.cobranca["canal"] = "EMAIL"
        self.cobranca["email"] = None

        permitido, motivo = validar_destinatario(
            self.cobranca
        )

        self.assertFalse(permitido)

    def test_email_preenchido(self):

        self.cobranca["canal"] = "EMAIL"

        permitido, motivo = validar_destinatario(
            self.cobranca
        )

        self.assertTrue(permitido)

    def test_canal_invalido(self):

        self.cobranca["canal"] = "SMS"

        permitido, motivo = validar_destinatario(
            self.cobranca
        )

        self.assertFalse(permitido)

if __name__ == "__main__":

    unittest.main()

    