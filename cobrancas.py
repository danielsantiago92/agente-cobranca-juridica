from banco_dados import conectar
from financeiro import formatar_moeda
from seguranca_operacional import (
    exigir_seguranca_operacional
)

from persistencia_protegida import (
    preparar_gravacao,
    preparar_leitura
)


def criar_indice(conexao):
    conexao.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
            idx_cobranca_aberta
        ON cobrancas (id_parcela)
        WHERE status IN ('PENDENTE', 'APROVADA')
    """)



def salvar_tarefas(conexao, tarefas):

    exigir_seguranca_operacional()

    quantidade = 0

    for tarefa in tarefas:

        protegido = preparar_gravacao(
            conexao,
            {"mensagem": tarefa["mensagem"]}
        )
                
        cursor = conexao.execute("""
            INSERT INTO cobrancas (
                id_parcela,
                canal,
                mensagem,
                saldo_centavos,
                status
            )
            SELECT ?, ?, ?, ?, ?
            WHERE NOT EXISTS (
                SELECT 1
                FROM cobrancas
                WHERE id_parcela = ?
            )
            ON CONFLICT DO NOTHING
        """, (
            tarefa["id_parcela"],
            "WHATSAPP",
            protegido["mensagem"],
            tarefa["saldo_centavos"],
            "PENDENTE",
            tarefa["id_parcela"]
        ))

        quantidade += cursor.rowcount

    return quantidade


def consultar_cobrancas(conexao):
    registros = conexao.execute("""
        SELECT
            cb.id_cobranca,
            c.nome,
            ct.numero_contrato,
            cb.canal,
            cb.saldo_centavos,
            cb.status,
            cb.data_registro
        FROM cobrancas cb
        INNER JOIN parcelas p
            ON cb.id_parcela = p.id_parcela
        INNER JOIN contratos ct
            ON p.id_contrato = ct.id_contrato
        INNER JOIN clientes c
            ON ct.id_cliente = c.id_cliente
        ORDER BY cb.id_cobranca
    """).fetchall()

    return preparar_leitura(
        conexao,
        registros
    )

def consultar_status_cobranca(conexao, id_parcela):

    registro = conexao.execute("""
        SELECT status
        FROM cobrancas
        WHERE id_parcela = ?
        ORDER BY id_cobranca DESC
        LIMIT 1
    """, (id_parcela,)).fetchone()

    if registro is None:
        return "SEM_REGISTRO"

    return registro["status"]


def main():

    exigir_seguranca_operacional()

    conexao = conectar()

    try:
        cobrancas = consultar_cobrancas(conexao)

        print("\n=== HISTORICO DE COBRANCAS ===\n")

        for cobranca in cobrancas:
            print(
                cobranca["id_cobranca"],
                "|",
                cobranca["nome"],
                "|",
                formatar_moeda(
                    cobranca["saldo_centavos"]
                ),
                "|",
                cobranca["canal"],
                "|",
                cobranca["status"]
            )

        print("\nTotal de registros:", len(cobrancas))

    finally:
        conexao.close()


if __name__ == "__main__":
    main()

