import logging
from datetime import date
from groq import APIError
from ia import consultar_ia
from financeiro import formatar_moeda
from privacidade_ia import preparar_contexto_ia


ABORDAGENS = {
    "CORDIAL": (
        "Estamos à disposição para esclarecimentos."
    ),

    "ACOLHEDORA": (
        "Caso tenha alguma dúvida, nossa equipe "
        "está à disposição para auxiliá-lo."
    ),

    "OBJETIVA": (
        "Solicitamos, por gentileza, que entre "
        "em contato com nosso setor financeiro."
    )
}


def escolher_abordagem(dias_atraso, cache=None):

    contexto = preparar_contexto_ia(
        dias_atraso
    )

    categoria = contexto["categoria_atraso"]

    if cache is not None and categoria in cache:

        return cache[categoria]

    abordagem = "CORDIAL"

    try:

        resposta = consultar_ia(contexto)

        if resposta in ABORDAGENS:

            abordagem = resposta

    except (APIError, ValueError):

        logging.warning(
            "IA indisponivel ou resposta invalida. "
            "Utilizando abordagem padrao."
        )

    if cache is not None:

        cache[categoria] = abordagem

    return abordagem


def montar_mensagem(parcela, abordagem):

    if abordagem not in ABORDAGENS:
        raise ValueError("Abordagem inválida.")

    partes_nome = parcela["nome"].split()

    nome = partes_nome[0] if partes_nome else "cliente"

    valor = formatar_moeda(
        parcela["saldo_centavos"]
    )

    vencimento = date.fromisoformat(
        parcela["data_vencimento"]
    ).strftime("%d/%m/%Y")

    complemento = ABORDAGENS[abordagem]

    return (
        f"Olá, {nome}! Tudo bem?\n\n"
        f"Identificamos em nosso controle financeiro "
        f"um saldo em aberto de {valor}, referente "
        f"à parcela com vencimento em {vencimento}.\n\n"
        f"Caso o pagamento já tenha sido realizado, "
        f"pedimos que nos informe para conferência.\n\n"
        f"{complemento}\n\n"
        f"Atenciosamente,\n"
        f"Equipe financeira do escritório."
    )


def gerar_mensagem_inteligente(parcela, cache=None):

    if not parcela["cobranca_permitida"]:

        raise ValueError(
            "Cobrança não permitida."
        )

    abordagem = escolher_abordagem(
        parcela["dias_atraso"],
        cache=cache
    )

    return montar_mensagem(parcela, abordagem)


def validar_mensagem(parcela, mensagem):

    return any(
        mensagem == montar_mensagem(parcela, abordagem)
        for abordagem in ABORDAGENS
    )


def main():

    parcela = {
        "nome": "Cliente Teste",
        "saldo_centavos": 50000,
        "data_vencimento": "2026-11-01",
        "dias_atraso": 29,
        "cobranca_permitida": True
    }

    print("\n=== MENSAGEM COM AUXILIO DA IA ===\n")

    print(gerar_mensagem_inteligente(parcela))

    print("\nNenhuma mensagem foi enviada.")


if __name__ == "__main__":
    main()
