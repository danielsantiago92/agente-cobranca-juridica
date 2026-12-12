
from banco_dados import conectar
from datetime import date, timedelta
from persistencia_protegida import preparar_gravacao


def cadastrar_clientes(conexao):
    clientes = [
        ("João Silva", 1, 1, 0),
        ("Maria Santos", 1, 1, 0),
        ("Pedro Costa", 1, 1, 0),
        ("Ana Oliveira", 1, 1, 0),
        ("Carlos Souza", 1, 1, 0),
        ("Fernanda Lima", 1, 1, 1),
        ("Roberto Alves", 1, 1, 0)
    ]

    clientes = [
        (
            preparar_gravacao(
                conexao,
                {"nome": nome}
            )["nome"],
            verificado,
            ativo,
            bloqueado
        )
        for nome, verificado, ativo, bloqueado
        in clientes
    ]

    conexao.executemany("""
        INSERT INTO clientes (
            nome,
            contato_verificado,
            ativo,
            cobranca_bloqueada
        )
        VALUES (?, ?, ?, ?)
    """, clientes)


def cadastrar_contratos(conexao):
    data_inicio = (date.today() - timedelta(days=60)).isoformat()

    contratos = [
        (1, "CTR-001", data_inicio, 300000, 0, None, 1),
        (2, "CTR-002", data_inicio, 0, 50000, 12, 1),
        (3, "CTR-003", data_inicio, 200000, 0, None, 1),
        (4, "CTR-004", data_inicio, 0, 80000, 12, 1),
        (5, "CTR-005", data_inicio, 0, 60000, 12, 1),
        (6, "CTR-006", data_inicio, 150000, 0, None, 1),
        (7, "CTR-007", data_inicio, 0, 70000, 12, 1)
    ]

    conexao.executemany("""
        INSERT INTO contratos (
            id_cliente,
            numero_contrato,
            data_inicio,
            valor_inicial_centavos,
            valor_mensal_centavos,
            quantidade_meses,
            contrato_validado
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(numero_contrato) DO NOTHING
    """, contratos)


def main():
    conexao = conectar()

    try:
        quantidade = conexao.execute(
            "SELECT COUNT(*) FROM clientes"
        ).fetchone()[0]

        if quantidade == 0:
            cadastrar_clientes(conexao)
            print("Clientes cadastrados com sucesso!")
        else:
            print("Clientes já cadastrados.")

        cadastrar_contratos(conexao)

        conexao.commit()

        print("Cadastro de contratos concluído!")

    except Exception as erro:
        conexao.rollback()
        print(f"Erro ao popular banco: {erro}")
        raise

    finally:
        conexao.close()


if __name__ == "__main__":
    main()
