
from banco_dados import conectar

from comunicacao import preparar_comunicacoes

from auditoria import (
    criar_tabela_auditoria,
    registrar_evento
)

from seguranca_operacional import (
    exigir_seguranca_operacional
)


def registrar_simulacao(
    conexao,
    id_cobranca,
    responsavel
):

    exigir_seguranca_operacional()

    if not responsavel.strip():

        raise ValueError(
            "Informe o responsável."
        )

    comunicacoes = preparar_comunicacoes(
        conexao
    )

    cobranca = next(
        (
            c for c in comunicacoes
            if c["id_cobranca"] == id_cobranca
        ),
        None
    )

    if cobranca is None:

        return "Cobrança aprovada não encontrada."

    if not cobranca["comunicacao_permitida"]:

        motivo = cobranca["motivo_comunicacao"]

        registrar_evento(
            conexao,
            id_cobranca,
            "BLOQUEIO",
            responsavel,
            f"Tentativa de simulação: {motivo}"
        )

        return f"Comunicação bloqueada: {motivo}"

    registrar_evento(
        conexao,
        id_cobranca,
        "SIMULACAO",
        responsavel,
        "Comunicação simulada. Nenhuma mensagem enviada."
    )

    return "Simulação registrada com sucesso!"


def main():

    exigir_seguranca_operacional()

    conexao = conectar()

    try:

        criar_tabela_auditoria(conexao)

        conexao.commit()

        print("\n=== COMUNICACAO MANUAL ===")

        id_informado = input(
            "ID da cobrança: "
        ).strip()

        if not id_informado.isdecimal():

            print("ID inválido.")

            return

        id_cobranca = int(id_informado)

        responsavel = input(
            "Nome do responsável: "
        ).strip()

        conexao.execute("BEGIN IMMEDIATE")

        resultado = registrar_simulacao(
            conexao,
            id_cobranca,
            responsavel
        )

        conexao.commit()

        print(resultado)

    except Exception as erro:

        conexao.rollback()

        print(f"Erro: {erro}")

    finally:

        conexao.close()


if __name__ == "__main__":

    main()
