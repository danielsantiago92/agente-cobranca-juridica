from persistencia_protegida import preparar_leitura
from banco_dados import conectar


EVENTOS_PERMITIDOS = {
    "SIMULACAO",
    "REVISAO",
    "APROVACAO",
    "CANCELAMENTO",
    "BLOQUEIO"
}


def criar_tabela_auditoria(conexao):

    conexao.execute("""
        CREATE TABLE IF NOT EXISTS auditoria (

            id_auditoria INTEGER
                PRIMARY KEY AUTOINCREMENT,

            id_cobranca INTEGER NOT NULL,

            evento TEXT NOT NULL,

            responsavel TEXT NOT NULL,

            detalhes TEXT,

            data_evento TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (id_cobranca)
                REFERENCES cobrancas(id_cobranca)

        )
    """)


def registrar_evento(
    conexao,
    id_cobranca,
    evento,
    responsavel,
    detalhes=""
):

    evento = evento.strip().upper()

    responsavel = responsavel.strip()

    if evento not in EVENTOS_PERMITIDOS:

        raise ValueError("Evento inválido.")

    if not responsavel:

        raise ValueError(
            "Informe o responsável."
        )

    cursor = conexao.execute("""
        INSERT INTO auditoria (

            id_cobranca,
            evento,
            responsavel,
            detalhes

        )

        VALUES (?, ?, ?, ?)

    """, (
        id_cobranca,
        evento,
        responsavel,
        detalhes
    ))

    return cursor.lastrowid


def consultar_auditoria(conexao):

    registros = conexao.execute("""
        SELECT

            a.id_auditoria,
            a.id_cobranca,
            c.nome,
            a.evento,
            a.responsavel,
            a.detalhes,
            a.data_evento

        FROM auditoria a

        INNER JOIN cobrancas cb
            ON a.id_cobranca = cb.id_cobranca

        INNER JOIN parcelas p
            ON cb.id_parcela = p.id_parcela

        INNER JOIN contratos ct
            ON p.id_contrato = ct.id_contrato

        INNER JOIN clientes c
            ON ct.id_cliente = c.id_cliente

        ORDER BY a.id_auditoria DESC

    """).fetchall()

    return preparar_leitura(
        conexao,
        registros
    )

def exibir_auditoria(registros):

    print("\n=== HISTORICO DE AUDITORIA ===\n")

    for registro in registros:

        print("=" * 60)

        print(
            "ID:",
            registro["id_auditoria"]
        )

        print(
            "Cobrança:",
            registro["id_cobranca"]
        )

        print("Cliente:", registro["nome"])

        print("Evento:", registro["evento"])

        print(
            "Responsável:",
            registro["responsavel"]
        )

        print("Detalhes:", registro["detalhes"])

        print("Data UTC:", registro["data_evento"])

    print("\nTotal de eventos:", len(registros))


def main():

    conexao = conectar()

    try:

        criar_tabela_auditoria(conexao)

        conexao.commit()

        print(
            "Tabela de auditoria criada com sucesso!"
        )

        registros = consultar_auditoria(
            conexao
        )

        exibir_auditoria(registros)

    finally:

        conexao.close()


if __name__ == "__main__":

    main()

