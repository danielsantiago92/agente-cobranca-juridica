from banco_dados import conectar

from auditoria import (
    criar_tabela_auditoria,
    registrar_evento
)

from seguranca_operacional import (
    exigir_seguranca_operacional
)


CANAIS_PERMITIDOS = {
    "WHATSAPP",
    "EMAIL"
}

def alterar_canal(
    conexao,
    id_cobranca,
    novo_canal,
    responsavel
):
    
    exigir_seguranca_operacional()

    novo_canal = novo_canal.strip().upper()

    responsavel = responsavel.strip()

    if novo_canal not in CANAIS_PERMITIDOS:

        raise ValueError("Canal inválido.")

    if not responsavel:

        raise ValueError(
            "Informe o responsável."
        )

    cobranca = conexao.execute("""
        SELECT
            id_cobranca,
            canal,
            status

        FROM cobrancas

        WHERE id_cobranca = ?

    """, (id_cobranca,)).fetchone()

    if cobranca is None:

        return "Cobrança não encontrada."

    if cobranca["status"] != "PENDENTE":

        return (
            "Somente cobranças pendentes "
            "podem ter o canal alterado."
        )

    canal_anterior = cobranca["canal"]

    if canal_anterior == novo_canal:

        return "O canal informado já está selecionado."

    cursor = conexao.execute("""
        UPDATE cobrancas

        SET canal = ?

        WHERE id_cobranca = ?

        AND status = 'PENDENTE'

    """, (
        novo_canal,
        id_cobranca
    ))

    if cursor.rowcount == 0:

        return "Não foi possível alterar o canal."

    registrar_evento(
        conexao,
        id_cobranca,
        "REVISAO",
        responsavel,
        f"Canal alterado de {canal_anterior} "
        f"para {novo_canal}."
    )

    return "Canal alterado com sucesso!"

def main():

    exigir_seguranca_operacional()

    conexao = conectar()

    try:

        criar_tabela_auditoria(conexao)

        conexao.commit()

        print("\n=== SELECAO DE CANAL ===\n")

        id_informado = input(
            "ID da cobrança: "
        ).strip()

        if not id_informado.isdecimal():

            print("ID inválido.")

            return

        id_cobranca = int(id_informado)

        print("\n1 - WhatsApp")
        print("2 - E-mail")

        opcao = input(
            "Escolha o canal: "
        ).strip()

        canais = {
            "1": "WHATSAPP",
            "2": "EMAIL"
        }

        if opcao not in canais:

            print("Opção inválida.")

            return

        novo_canal = canais[opcao]

        responsavel = input(
            "Nome do responsável: "
        ).strip()

        conexao.execute("BEGIN IMMEDIATE")

        resultado = alterar_canal(
            conexao,
            id_cobranca,
            novo_canal,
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

    