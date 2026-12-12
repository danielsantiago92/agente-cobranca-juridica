from banco_dados import conectar

from financeiro import (
    analisar_financeiro,
    formatar_moeda
)

from envio import (
    consultar_aprovadas,
    validar_envio,
    validar_destinatario,
    validar_politica_contato
)

from seguranca_operacional import (
    exigir_seguranca_operacional
)


def preparar_comunicacoes(conexao):

    exigir_seguranca_operacional()

    cobrancas = consultar_aprovadas(conexao)

    parcelas = analisar_financeiro(conexao)

    mapa_parcelas = {
        p["id_parcela"]: p
        for p in parcelas
    }

    resultado = []

    for cobranca in cobrancas:

        registro = dict(cobranca)

        parcela = mapa_parcelas.get(
            cobranca["id_parcela"]
        )

        permitido, motivo = validar_envio(
            cobranca,
            parcela
        )

        if permitido:

            permitido, motivo = validar_destinatario(
                cobranca
            )

        if permitido:

            permitido, motivo = validar_politica_contato(
                conexao,
                cobranca
            )

        registro["comunicacao_permitida"] = permitido

        registro["motivo_comunicacao"] = motivo

        if not permitido:

            registro["mensagem"] = None

        resultado.append(registro)

    return resultado


def exibir_comunicacoes(comunicacoes):

    print("\n=== CENTRAL DE COMUNICACAO ===\n")

    liberadas = 0

    bloqueadas = 0

    for comunicacao in comunicacoes:

        print("=" * 60)

        print("ID:", comunicacao["id_cobranca"])

        print("Cliente:", comunicacao["nome"])

        print("Canal:", comunicacao["canal"])

        print(
            "Saldo:",
            formatar_moeda(
                comunicacao["saldo_centavos"]
            )
        )

        if comunicacao["comunicacao_permitida"]:

            print("Status: PREVIA LIBERADA")

            print("\nMensagem:\n")

            print(comunicacao["mensagem"])

            liberadas += 1

        else:

            print("Status: BLOQUEADA")

            print(
                "Motivo:",
                comunicacao["motivo_comunicacao"]
            )

            bloqueadas += 1

    print("\n=== RESUMO ===\n")

    print("Total analisado:", len(comunicacoes))

    print("Liberadas:", liberadas)

    print("Bloqueadas:", bloqueadas)

    print("\nNenhuma mensagem foi enviada.")


def main():

    exigir_seguranca_operacional()

    conexao = conectar()

    try:

        comunicacoes = preparar_comunicacoes(
            conexao
        )

        exibir_comunicacoes(comunicacoes)

    finally:

        conexao.close()


if __name__ == "__main__":

    main()
