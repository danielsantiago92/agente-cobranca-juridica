from banco_dados import conectar
from financeiro import analisar_financeiro, formatar_moeda
from conformidade import verificar_conformidade
from mensagens import validar_mensagem
from auditoria import registrar_evento
from persistencia_protegida import preparar_leitura

from seguranca_operacional import (
    exigir_seguranca_operacional
)


def listar_pendentes(conexao):

    registros = conexao.execute("""
        SELECT
            cb.id_cobranca,
            cb.id_parcela,
            c.nome,
            cb.canal,
            cb.saldo_centavos,
            cb.mensagem

        FROM cobrancas cb

        INNER JOIN parcelas p
            ON cb.id_parcela = p.id_parcela

        INNER JOIN contratos ct
            ON p.id_contrato = ct.id_contrato

        INNER JOIN clientes c
            ON ct.id_cliente = c.id_cliente

        WHERE cb.status = 'PENDENTE'

        ORDER BY cb.id_cobranca

    """).fetchall()

    return preparar_leitura(
        conexao,
        registros
    )


def aprovar_cobranca(conexao, id_cobranca, responsavel):

    exigir_seguranca_operacional()

    if not responsavel.strip():
        return "Informe o nome do responsável."

    cobranca = conexao.execute("""
        SELECT *
        FROM cobrancas
        WHERE id_cobranca = ?
          AND status = 'PENDENTE'
    """, (id_cobranca,)).fetchone()

    if cobranca is None:
        return "Cobrança pendente não encontrada."

    cobranca = preparar_leitura(
        conexao,
        [cobranca]
    )[0]

    parcelas = analisar_financeiro(conexao)

    parcela = next(
        (
            p for p in parcelas
            if p["id_parcela"] == cobranca["id_parcela"]
        ),
        None
    )

    if parcela is None:
        return "Parcela não encontrada."

    permitido, motivo = verificar_conformidade(parcela)

    if not permitido:

        conexao.execute("""
            UPDATE cobrancas
            SET status = 'BLOQUEADA',
                motivo_bloqueio = ?
            WHERE id_cobranca = ?
              AND status = 'PENDENTE'
        """, (motivo, id_cobranca))

        registrar_evento(
            conexao,
            id_cobranca,
            "BLOQUEIO",
            responsavel,
            motivo
        )
        return f"Cobrança bloqueada: {motivo}"

    if (
    parcela["saldo_centavos"] != cobranca["saldo_centavos"]
    or not validar_mensagem(
        parcela,
        cobranca["mensagem"]
       )
    ):

        conexao.execute("""
            UPDATE cobrancas
            SET status = 'CANCELADA',
                motivo_bloqueio = ?
            WHERE id_cobranca = ?
              AND status = 'PENDENTE'
        """, (
            "Dados alterados. Necessária nova análise.",
            id_cobranca
        ))

        registrar_evento(
            conexao,
            id_cobranca,
            "CANCELAMENTO",
            responsavel,
            "Dados alterados. Necessária nova análise."
        )

        return "Dados alterados. Cobrança cancelada."

    cursor = conexao.execute("""
        UPDATE cobrancas
        SET status = 'APROVADA',
            aprovado_por = ?,
            data_aprovacao = CURRENT_TIMESTAMP
        WHERE id_cobranca = ?
          AND status = 'PENDENTE'
    """, (responsavel, id_cobranca))

    if cursor.rowcount == 0:

       return "Não foi possível aprovar a cobrança."

    registrar_evento(
        conexao,
        id_cobranca,
        "APROVACAO",
        responsavel,
        "Cobrança aprovada após revisão."
     )

    return "Cobrança aprovada com sucesso!"



def cancelar_cobranca(
    conexao,
    id_cobranca,
    motivo,
    responsavel=""
):

    exigir_seguranca_operacional()

    if not motivo.strip():

        return "Informe o motivo do cancelamento."

    if not responsavel.strip():

        return "Informe o responsável."

    cursor = conexao.execute("""
        UPDATE cobrancas

        SET status = 'CANCELADA',
            motivo_bloqueio = ?

        WHERE id_cobranca = ?

        AND status = 'PENDENTE'

    """, (
        motivo,
        id_cobranca
    ))

    if cursor.rowcount == 0:

        return "Cobrança pendente não encontrada."

    registrar_evento(
        conexao,
        id_cobranca,
        "CANCELAMENTO",
        responsavel,
        motivo
    )

    return "Cobrança cancelada com sucesso!"


def exibir_pendentes(conexao):

    cobrancas = listar_pendentes(conexao)

    print("\n=== COBRANCAS PENDENTES ===\n")

    for cobranca in cobrancas:

        print("=" * 60)
        print("ID:", cobranca["id_cobranca"])
        print("Cliente:", cobranca["nome"])

        print(
            "Saldo:",
            formatar_moeda(cobranca["saldo_centavos"])
        )

        print("\nMensagem:\n")
        print(cobranca["mensagem"])

    print("\nTotal de pendências:", len(cobrancas))


def main():

    exigir_seguranca_operacional()

    conexao = conectar()

    try:

        while True:

            print("\n=== CENTRAL DE APROVACAO ===")
            print("1 - Listar cobranças pendentes")
            print("2 - Aprovar cobrança")
            print("3 - Cancelar cobrança")
            print("0 - Sair")

            opcao = input("\nEscolha uma opção: ")

            if opcao == "1":

                exibir_pendentes(conexao)

            elif opcao in ("2", "3"):

                id_informado = input("ID da cobrança: ")

                if not id_informado.isdecimal():
                    print("ID inválido.")
                    continue

                id_cobranca = int(id_informado)

                if opcao == "2":

                    responsavel = input(
                        "Nome do responsável: "
                    )

                    conexao.execute("BEGIN IMMEDIATE")

                    resultado = aprovar_cobranca(
                        conexao,
                        id_cobranca,
                        responsavel
                    )

                else:

                    motivo = input(
                        "Motivo do cancelamento: "
                    )

                    responsavel = input(
                        "Nome do responsável: "
                    ).strip()

                    conexao.execute("BEGIN IMMEDIATE")

                    resultado = cancelar_cobranca(
                        conexao,
                        id_cobranca,
                        motivo,
                        responsavel
                    )

                conexao.commit()
                print(resultado)

            elif opcao == "0":

                print("Central encerrada.")
                break

            else:

                print("Opção inválida.")

    except Exception as erro:

        conexao.rollback()
        print(f"Erro: {erro}")
        raise

    finally:

        conexao.close()


if __name__ == "__main__":
    main()

