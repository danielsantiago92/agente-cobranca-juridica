
import unittest
import sqlite3

from datetime import datetime, timedelta

from politica_contato import (
    verificar_horario,
    verificar_frequencia
)

class TestPoliticaContato(unittest.TestCase):

    def setUp(self):

        self.agora = datetime(2026, 12, 1, 10, 0)

        self.conexao = sqlite3.connect(":memory:")

        self.conexao.row_factory = sqlite3.Row

        self.conexao.executescript("""
            CREATE TABLE contratos (
                id_contrato INTEGER PRIMARY KEY,
                id_cliente INTEGER
            );

            CREATE TABLE parcelas (
                id_parcela INTEGER PRIMARY KEY,
                id_contrato INTEGER
            );

            CREATE TABLE cobrancas (
                id_cobranca INTEGER PRIMARY KEY,
                id_parcela INTEGER,
                status TEXT,
                data_envio TEXT
            );

            INSERT INTO contratos VALUES (1, 1);

            INSERT INTO parcelas VALUES (1, 1);
        """)

    def tearDown(self):

        self.conexao.close()

    def registrar_contato(self, dias):

        data_envio = self.agora - timedelta(days=dias)

        self.conexao.execute("""
            INSERT INTO cobrancas (
                id_parcela,
                status,
                data_envio
            )

            VALUES (?, ?, ?)

        """, (
            1,
            "ENVIADA",
            data_envio.isoformat()
        ))

    def test_horario_permitido(self):

        permitido, motivo = verificar_horario(
            self.agora
        )

        self.assertTrue(permitido)

    def test_antes_das_nove(self):

        agora = self.agora.replace(hour=8)

        permitido, motivo = verificar_horario(agora)

        self.assertFalse(permitido)

    def test_inicio_exato(self):

        agora = self.agora.replace(hour=9)

        permitido, motivo = verificar_horario(agora)

        self.assertTrue(permitido)

    def test_limite_das_dezessete(self):

        agora = self.agora.replace(hour=17)

        permitido, motivo = verificar_horario(agora)

        self.assertFalse(permitido)

    def test_sabado(self):

        agora = datetime(2026, 12, 5, 10, 0)

        permitido, motivo = verificar_horario(agora)

        self.assertFalse(permitido)

    def test_domingo(self):

        agora = datetime(2026, 12, 6, 10, 0)

        permitido, motivo = verificar_horario(agora)

        self.assertFalse(permitido)

    def test_sem_contatos_anteriores(self):

        permitido, motivo = verificar_frequencia(
            self.conexao,
            1,
            self.agora
        )

        self.assertTrue(permitido)

    def test_contato_recente(self):

        self.registrar_contato(5)

        permitido, motivo = verificar_frequencia(
            self.conexao,
            1,
            self.agora
        )

        self.assertFalse(permitido)

    def test_intervalo_minimo(self):

        self.registrar_contato(10)

        permitido, motivo = verificar_frequencia(
            self.conexao,
            1,
            self.agora
        )

        self.assertTrue(permitido)

    def test_limite_de_contatos(self):

        self.registrar_contato(12)

        self.registrar_contato(25)

        permitido, motivo = verificar_frequencia(
            self.conexao,
            1,
            self.agora
        )

        self.assertFalse(permitido)

        self.assertEqual(
            motivo,
            "Limite de contatos atingido."
        )

    def test_contato_antigo(self):

        self.registrar_contato(35)

        permitido, motivo = verificar_frequencia(
            self.conexao,
            1,
            self.agora
        )

        self.assertTrue(permitido)

    def test_data_futura(self):

        self.registrar_contato(-1)

        permitido, motivo = verificar_frequencia(
            self.conexao,
            1,
            self.agora
        )

        self.assertFalse(permitido)

if __name__ == "__main__":

    unittest.main()

    