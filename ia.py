
import os

from dotenv import load_dotenv
from groq import Groq

from privacidade_ia import (
    serializar_contexto_ia
)


load_dotenv()


ABORDAGENS_PERMITIDAS = frozenset({
    "CORDIAL",
    "ACOLHEDORA",
    "OBJETIVA"
})


INSTRUCAO_SISTEMA = """
Você é um assistente administrativo de um
escritório de advocacia brasileiro.

Sua única tarefa é escolher uma abordagem
respeitosa para uma comunicação financeira.

As abordagens permitidas são:

CORDIAL
ACOLHEDORA
OBJETIVA

Não escreva mensagens de cobrança.
Não faça ameaças.
Não utilize linguagem constrangedora.
Não solicite informações pessoais.
Não tome decisões jurídicas.

Responda exclusivamente com uma das
três abordagens permitidas.
"""


def consultar_ia(contexto):

    contexto_seguro = serializar_contexto_ia(
        contexto
    )

    if os.getenv(
        "IA_HABILITADA", "true"
    ).strip().lower() != "true":

        return "CORDIAL"

    chave = os.getenv("GROQ_API_KEY")

    modelo = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    if not chave:

        raise ValueError(
            "Chave da API não configurada."
        )

    cliente = Groq(
        api_key=chave,
        timeout=15.0,
        max_retries=0
    )

    resposta = cliente.chat.completions.create(

        model=modelo,

        messages=[
            {
                "role": "system",
                "content": INSTRUCAO_SISTEMA
            },
            {
                "role": "user",
                "content": contexto_seguro
            }
        ],

        temperature=0.3,

        max_completion_tokens=1024
    )

    if not resposta.choices:

        raise ValueError(
            "Nenhuma resposta recebida da IA."
        )

    escolha = resposta.choices[0]

    if escolha.finish_reason != "stop":

        raise ValueError(
            "Resposta incompleta da IA."
        )

    abordagem = (
        escolha.message.content or ""
    ).strip().upper()

    if abordagem not in ABORDAGENS_PERMITIDAS:

        raise ValueError(
            "Abordagem não autorizada."
        )

    return abordagem
