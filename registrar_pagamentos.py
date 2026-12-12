
from banco_dados import conectar
from datetime import date


def buscar_parcela(conexao, numero_contrato, numero_parcela):
    parcela = conexao.execute("""
        SELECT parcelas.id_parcela
        FROM parcelas
        INNER JOIN contratos
            ON parcelas.id_contrato = contratos.id_contrato
        WHERE contratos.numero_contrato = ?
          AND parcelas.numero_parcela = ?
    """, (numero_contrato, numero_parcela)).fetchone()

    if parcela is None:
        raise ValueError(
            f"Parcela não encontrada: {numero_contrato}"
        )

    return parcela["id_parcela"]


def registrar_pagamentos(conexao):
    pagamentos = [
        ("CTR-003", 1, 80000, "PIX", "PG-001", "CONFIRMADO"),
        ("CTR-004", 1, 80000, "PIX", "PG-002", "CONFIRMADO"),
        ("CTR-007", 1, 70000, "PIX", "PG-003", "PENDENTE")
    ]

    for contrato, numero, valor, forma, referencia, status in pagamentos:

        id_parcela = buscar_parcela(
            conexao,
            contrato,
            numero
        )

        conexao.execute("""
            INSERT INTO pagamentos (
                id_parcela,
                valor_centavos,
                data_pagamento,
                forma_pagamento,
                referencia_pagamento,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(referencia_pagamento) DO NOTHING
        """, (
            id_parcela,
            valor,
            date.today().isoformat(),
            forma,
            referencia,
            status
        ))


def registrar_contestacao(conexao):
    id_parcela = buscar_parcela(
        conexao,
        "CTR-005",
        1
    )

    conexao.execute("""
        UPDATE parcelas
        SET contestada = 1
        WHERE id_parcela = ?
    """, (id_parcela,))


def main():
    conexao = conectar()

    try:
        registrar_pagamentos(conexao)
        registrar_contestacao(conexao)

        conexao.commit()

        print("Pagamentos registrados com sucesso!")
        print("Contestação registrada com sucesso!")

    except Exception as erro:
        conexao.rollback()
        print(f"Erro ao registrar pagamentos: {erro}")
        raise

    finally:
        conexao.close()


if __name__ == "__main__":
    main()
