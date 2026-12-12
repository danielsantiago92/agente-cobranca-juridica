
from cryptography.fernet import (
    Fernet,
    InvalidToken
)


def gerar_chave():

    return Fernet.generate_key()


def criar_criptografador(chave):

    return Fernet(chave)


def criptografar_texto(texto, chave):

    if not isinstance(texto, str):

        raise TypeError(
            "O conteúdo precisa ser um texto."
        )

    criptografador = criar_criptografador(
        chave
    )

    dados = texto.encode("utf-8")

    dados_criptografados = (
        criptografador.encrypt(dados)
    )

    return dados_criptografados.decode(
        "ascii"
    )


def descriptografar_texto(texto, chave):

    if not isinstance(texto, str):

        raise TypeError(
            "O conteúdo precisa ser um texto."
        )

    criptografador = criar_criptografador(
        chave
    )

    try:

        dados = texto.encode("ascii")

        dados_originais = (
            criptografador.decrypt(dados)
        )

        return dados_originais.decode(
            "utf-8"
        )

    except (
        InvalidToken,
        UnicodeError
    ):

        raise ValueError(
            "Não foi possível descriptografar "
            "o conteúdo."
        ) from None


def main():

    print(
        "\n=== TESTE DE CRIPTOGRAFIA ===\n"
    )

    chave = gerar_chave()

    texto = "Cliente Teste"

    texto_criptografado = (
        criptografar_texto(
            texto,
            chave
        )
    )

    texto_recuperado = (
        descriptografar_texto(
            texto_criptografado,
            chave
        )
    )

    print(
        f"Texto original: {texto}"
    )

    print(
        f"Texto criptografado: "
        f"{texto_criptografado}"
    )

    print(
        f"Texto recuperado: "
        f"{texto_recuperado}"
    )

    print(
        f"Integridade preservada: "
        f"{texto == texto_recuperado}"
    )

    print(
        "\n=== TESTE COM CHAVE INCORRETA ===\n"
    )

    outra_chave = gerar_chave()

    try:

        descriptografar_texto(
            texto_criptografado,
            outra_chave
        )

    except ValueError:

        print(
            "Acesso negado: chave incorreta."
        )

    else:

        raise RuntimeError(
            "Falha no teste de criptografia."
        )

    print(
        "\nTeste concluído com sucesso."
    )


if __name__ == "__main__":

    main()

