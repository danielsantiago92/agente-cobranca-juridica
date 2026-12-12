from banco_dados import conectar
from datetime import date, timedelta
from calendar import monthrange

def adicionar_meses(data, meses):
    mes = data.month - 1 + meses
    ano = data.year + mes // 12
    mes = mes % 12 + 1

    dia = min(data.day, monthrange(ano, mes)[1])

    return date(ano, mes, dia)


def inserir_parcela(
    conexao,
    id_contrato,
    tipo,
    numero,
    valor,
    vencimento
):
    conexao.execute("""
        INSERT INTO parcelas (
            id_contrato,
            tipo_honorario,
            numero_parcela,
            valor_centavos,
            data_vencimento
        )
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT (
            id_contrato,
            tipo_honorario,
            numero_parcela
        ) DO NOTHING
    """, (
        id_contrato,
        tipo,
        numero,
        valor,
        vencimento.isoformat()
    ))


def gerar_parcelas(conexao):
    contratos = conexao.execute("""
        SELECT *
        FROM contratos
        WHERE ativo = 1
          AND contrato_validado = 1
    """).fetchall()

    for contrato in contratos:
        id_contrato = contrato["id_contrato"]

        data_inicio = date.fromisoformat(
            contrato["data_inicio"]
        )

        valor_inicial = contrato["valor_inicial_centavos"]
        valor_mensal = contrato["valor_mensal_centavos"]
        quantidade = contrato["quantidade_meses"] or 0

        if valor_inicial > 0:
            vencimento = data_inicio + timedelta(days=10)

            inserir_parcela(
                conexao,
                id_contrato,
                "INICIAL",
                1,
                valor_inicial,
                vencimento
            )

        if valor_mensal > 0:
            for numero in range(1, quantidade + 1):
                vencimento = adicionar_meses(
                    data_inicio,
                    numero
                )

                inserir_parcela(
                    conexao,
                    id_contrato,
                    "MENSAL",
                    numero,
                    valor_mensal,
                    vencimento
                )


def main():
    conexao = conectar()

    try:
        gerar_parcelas(conexao)

        quantidade = conexao.execute("""
            SELECT COUNT(*) FROM parcelas
        """).fetchone()[0]

        conexao.commit()

        print("Parcelas geradas com sucesso!")
        print(f"Total de parcelas: {quantidade}")

    except Exception as erro:
        conexao.rollback()
        print(f"Erro ao gerar parcelas: {erro}")
        raise

    finally:
        conexao.close()

if __name__ == "__main__":
    main()

    

