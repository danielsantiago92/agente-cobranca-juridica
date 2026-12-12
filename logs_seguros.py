
import re
import logging


PADROES_SENSIVEIS = (

    (
        r"(?i)\b(?:senha|password|api_key|"
        r"groq_api_key|token|authorization)"
        r"\s*[:=]\s*[^\r\n]+",
        "[CREDENCIAL OCULTADA]"
    ),

    (
        r"(?i)\bbearer\s+[^\s,;]+",
        "[TOKEN OCULTADO]"
    ),

    (
        r"\bgsk_[A-Za-z0-9_-]+",
        "[CHAVE API OCULTADA]"
    ),

    (
        r"\b[A-Za-z0-9._%+-]+"
        r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL OCULTADO]"
    ),

    (
        r"(?<!\d)\d{3}\.?\d{3}\.?"
        r"\d{3}-?\d{2}(?!\d)",
        "[CPF OU IDENTIFICADOR OCULTADO]"
    ),

    (
        r"(?<!\d)(?:\+?55\s*)?"
        r"\(?\d{2}\)?\s*"
        r"\d{4,5}[-\s]?\d{4}(?!\d)",
        "[TELEFONE OCULTADO]"
    )
)


def sanitizar_log(mensagem):

    texto = str(mensagem)

    for padrao, substituicao in PADROES_SENSIVEIS:

        texto = re.sub(
            padrao,
            substituicao,
            texto
        )

    return texto


class FormatadorSeguro(logging.Formatter):

    def format(self, registro):

        mensagem = super().format(registro)

        return sanitizar_log(mensagem)


def main():

    logger = logging.getLogger(
        "teste_privacidade"
    )

    logger.setLevel(logging.INFO)

    logger.propagate = False

    handler = logging.StreamHandler()

    formatador = FormatadorSeguro(
        "%(levelname)s - %(message)s"
    )

    handler.setFormatter(formatador)

    logger.addHandler(handler)

    print("\n=== TESTE DE LOGS SEGUROS ===\n")

    logger.info(
        "Automação iniciada."
    )

    logger.info(
        "Email: joao@example.com"
    )

    logger.info(
        "CPF: 123.456.789-00"
    )

    logger.info(
        "Telefone: +55 (21) 99999-1234"
    )

    logger.info(
        "senha=SenhaFicticia123"
    )

    logger.info(
        "GROQ_API_KEY=gsk_chaveficticia"
    )

    logger.info(
        "Token: token_ficticio"
    )

    logger.info(
        "Cobranças processadas: %s",
        7
    )

    logger.info(
        "Automação concluída com sucesso."
    )


if __name__ == "__main__":

    main()
