
from banco_dados import conectar
from persistencia_protegida import preparar_leitura

def consultar_clientes():
    conexao = conectar()

    clientes = conexao.execute("""
        SELECT * FROM clientes
        ORDER BY id_cliente
    """).fetchall()

    for cliente in preparar_leitura(conexao, clientes):
        print(dict(cliente))

    conexao.close()


def consultar_contratos():
    conexao = conectar()

    contratos = conexao.execute("""
        SELECT
            clientes.nome,
            contratos.numero_contrato,
            contratos.valor_inicial_centavos,
            contratos.valor_mensal_centavos,
            contratos.quantidade_meses
        FROM contratos
        INNER JOIN clientes
            ON contratos.id_cliente = clientes.id_cliente
        ORDER BY contratos.id_contrato
    """).fetchall()

    for contrato in preparar_leitura(conexao, contratos):
        print(dict(contrato))

    conexao.close()


def consultar_parcelas():
    conexao = conectar()

    parcelas = conexao.execute("""
        SELECT
            clientes.nome,
            contratos.numero_contrato,
            parcelas.tipo_honorario,
            parcelas.numero_parcela,
            parcelas.valor_centavos,
            parcelas.data_vencimento
        FROM parcelas
        INNER JOIN contratos
            ON parcelas.id_contrato = contratos.id_contrato
        INNER JOIN clientes
            ON contratos.id_cliente = clientes.id_cliente
        ORDER BY parcelas.id_parcela
    """).fetchall()

    parcelas = preparar_leitura(conexao, parcelas)

    parcelas.sort(
        key=lambda p: (
            p["nome"],
            p["data_vencimento"]
        )
    )

    for parcela in parcelas:
        print(dict(parcela))

    conexao.close()

def consultar_pagamentos():
    conexao = conectar()

    pagamentos = conexao.execute("""
        SELECT
            clientes.nome,
            contratos.numero_contrato,
            pagamentos.valor_centavos,
            pagamentos.forma_pagamento,
            pagamentos.status
        FROM pagamentos
        INNER JOIN parcelas
            ON pagamentos.id_parcela = parcelas.id_parcela
        INNER JOIN contratos
            ON parcelas.id_contrato = contratos.id_contrato
        INNER JOIN clientes
            ON contratos.id_cliente = clientes.id_cliente
        ORDER BY pagamentos.id_pagamento
    """).fetchall()

    for pagamento in preparar_leitura(conexao, pagamentos):
        print(dict(pagamento))

    conexao.close()

if __name__ == "__main__":
    consultar_pagamentos()




