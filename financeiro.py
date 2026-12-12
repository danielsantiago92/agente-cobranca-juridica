from banco_dados import conectar
from datetime import date
from decimal import Decimal
from persistencia_protegida import preparar_leitura

def formatar_moeda(centavos):
    valor = Decimal(centavos) / 100

    return (
        f"R$ {valor:,.2f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def consultar_parcelas(conexao):
    registros = conexao.execute("""
        SELECT
            p.id_parcela,
            c.nome,
            ct.numero_contrato,
            p.tipo_honorario,
            p.numero_parcela,
            p.valor_centavos,
            p.data_vencimento,
            p.cancelada,
            p.contestada,
            c.cobranca_bloqueada,
            c.contato_verificado,
            c.ativo AS cliente_ativo,
            ct.ativo AS contrato_ativo,
            ct.contrato_validado,

            COALESCE(SUM(
                CASE
                    WHEN pg.status = 'CONFIRMADO'
                    THEN pg.valor_centavos
                    ELSE 0
                END
            ), 0) AS valor_pago,

            COALESCE(SUM(
                CASE
                    WHEN pg.status = 'PENDENTE'
                    THEN pg.valor_centavos
                    ELSE 0
                END
            ), 0) AS valor_pendente,

            COALESCE(SUM(
                CASE
                    WHEN pg.status = 'ESTORNADO'
                    THEN pg.valor_centavos
                    ELSE 0
                END
            ), 0) AS valor_estornado

        FROM parcelas p

        INNER JOIN contratos ct
            ON p.id_contrato = ct.id_contrato

        INNER JOIN clientes c
            ON ct.id_cliente = c.id_cliente

        LEFT JOIN pagamentos pg
            ON p.id_parcela = pg.id_parcela

        GROUP BY p.id_parcela

        ORDER BY p.id_parcela

    """).fetchall()

    parcelas = preparar_leitura(
        conexao,
        registros
    )

    return sorted(
        parcelas,
        key=lambda p: (
            p["nome"],
            p["data_vencimento"]
        )
    )


def classificar_parcela(parcela, saldo, hoje):
    vencimento = date.fromisoformat(
        parcela["data_vencimento"]
    )

    if parcela["cancelada"]:
        return "CANCELADA"

    if parcela["valor_pago"] > parcela["valor_centavos"]:
        return "PAGAMENTO_EXCEDENTE"

    if saldo == 0:
        return "QUITADA"

    if vencimento < hoje:
        if parcela["valor_pago"] > 0:
            return "PARCIAL_ATRASADA"

        return "ATRASADA"

    if vencimento == hoje:
        return "VENCE_HOJE"

    if parcela["valor_pago"] > 0:
        return "PARCIAL_A_VENCER"

    return "A_VENCER"



def analisar_financeiro(conexao):
    parcelas = consultar_parcelas(conexao)
    hoje = date.today()

    resultado = []

    for parcela in parcelas:
        registro = dict(parcela)

        valor = registro["valor_centavos"]
        pago = registro["valor_pago"]

        saldo = max(valor - pago, 0)

        vencimento = date.fromisoformat(
            registro["data_vencimento"]
        )

        status = classificar_parcela(
            registro,
            saldo,
            hoje
        )

        if registro["cancelada"]:
            saldo = 0

        dias_atraso = (
            max((hoje - vencimento).days, 0)
            if saldo > 0 else 0
        )

        registro["saldo_centavos"] = saldo
        registro["dias_atraso"] = dias_atraso
        registro["status_financeiro"] = status

        resultado.append(registro)

    return resultado

def gerar_resumo(parcelas):
    hoje = date.today().isoformat()

    ativas = [
        p for p in parcelas
        if not p["cancelada"]
    ]

    return {
        "total_parcelas": len(ativas),

        "total_contratado": sum(
            p["valor_centavos"] for p in ativas
        ),

        "total_recebido": sum(
            p["valor_pago"] for p in ativas
        ),

        "saldo_total": sum(
            p["saldo_centavos"] for p in ativas
        ),

        "saldo_vencido": sum(
            p["saldo_centavos"] for p in ativas
            if p["data_vencimento"] < hoje
        ),

        "saldo_a_vencer": sum(
            p["saldo_centavos"] for p in ativas
            if p["data_vencimento"] > hoje
        ),

        "saldo_vence_hoje": sum(
            p["saldo_centavos"] for p in ativas
            if p["data_vencimento"] == hoje
        ),

        "pagamentos_pendentes": sum(
            p["valor_pendente"] for p in ativas
        )
    }


def main():
    conexao = conectar()

    try:
        parcelas = analisar_financeiro(conexao)

        print("\n=== PARCELAS VENCIDAS ===\n")

        for parcela in parcelas:
            if parcela["dias_atraso"] > 0:
                print(
                    parcela["nome"],
                    "|",
                    formatar_moeda(
                        parcela["saldo_centavos"]
                    ),
                    "|",
                    parcela["dias_atraso"],
                    "dias de atraso",
                    "|",
                    parcela["status_financeiro"]
                )

        resumo = gerar_resumo(parcelas)

        print("\n=== RESUMO FINANCEIRO ===\n")

        for chave, valor in resumo.items():
            if chave == "total_parcelas":
                print(f"{chave}: {valor}")
            else:
                print(
                    f"{chave}: {formatar_moeda(valor)}"
                )

    finally:
        conexao.close()


if __name__ == "__main__":
    main()

