
import hashlib
import hmac

from pathlib import Path


def ler_conteudo_recuperacao(arquivo):

    arquivo = Path(arquivo)

    if not arquivo.is_file():

        raise FileNotFoundError(
            "Arquivo de recuperação não encontrado."
        )

    if arquivo.suffix.lower() != ".rec":

        raise ValueError(
            "Extensão de arquivo inválida."
        )

    conteudo = arquivo.read_bytes()

    if len(conteudo) != 160:

        raise ValueError(
            "Tamanho de arquivo inválido."
        )

    return conteudo


def calcular_identidade_conteudo(conteudo):

    if not isinstance(conteudo, bytes):

        raise TypeError(
            "O conteúdo deve estar em bytes."
        )

    if len(conteudo) != 160:

        raise ValueError(
            "Tamanho de conteúdo inválido."
        )

    return hashlib.sha256(
        conteudo
    ).hexdigest()


def normalizar_identidade(identidade):

    if not isinstance(identidade, str):

        raise TypeError(
            "A identidade deve ser um texto."
        )

    identidade = identidade.strip().lower()

    if len(identidade) != 64:

        raise ValueError(
            "Tamanho de identidade inválido."
        )

    if any(
        caractere not in "0123456789abcdef"
        for caractere in identidade
    ):

        raise ValueError(
            "Identidade hexadecimal inválida."
        )

    return identidade


def validar_identidade_conteudo(
    conteudo,
    identidade_esperada
):

    identidade_esperada = normalizar_identidade(
        identidade_esperada
    )

    identidade_atual = calcular_identidade_conteudo(
        conteudo
    )

    return hmac.compare_digest(
        identidade_atual,
        identidade_esperada
    )


def calcular_identidade(arquivo):

    conteudo = ler_conteudo_recuperacao(
        arquivo
    )

    return calcular_identidade_conteudo(
        conteudo
    )


def validar_identidade(
    arquivo,
    identidade_esperada
):

    identidade_esperada = normalizar_identidade(
        identidade_esperada
    )

    conteudo = ler_conteudo_recuperacao(
        arquivo
    )

    return validar_identidade_conteudo(
        conteudo,
        identidade_esperada
    )
