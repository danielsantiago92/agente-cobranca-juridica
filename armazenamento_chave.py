
from criptografia import (
    gerar_chave,
    criar_criptografador,
    criptografar_texto,
    descriptografar_texto
)

from protecao_windows import (
    proteger_dados,
    recuperar_dados
)


VERSAO = b"DPAPI1"


def validar_chave(chave):

    if not isinstance(chave, bytes):

        raise TypeError(
            "A chave precisa estar em bytes."
        )

    if len(chave) != 44:

        raise ValueError(
            "Tamanho de chave inválido."
        )

    criar_criptografador(chave)

    return True


def proteger_chave(chave):

    validar_chave(chave)

    conteudo = proteger_dados(chave)

    return VERSAO + conteudo


def chave_esta_protegida(conteudo):

    if not isinstance(conteudo, bytes):

        return False

    return (
        conteudo.startswith(VERSAO)
        and len(conteudo) > len(VERSAO)
    )


def recuperar_chave(conteudo):

    if not isinstance(conteudo, bytes):

        raise TypeError(
            "O conteúdo precisa estar em bytes."
        )

    if not chave_esta_protegida(conteudo):

        raise ValueError(
            "Formato de chave protegida inválido."
        )

    dados_protegidos = conteudo[
        len(VERSAO):
    ]

    chave = recuperar_dados(
        dados_protegidos
    )

    validar_chave(chave)

    return chave


def validar_protecao(chave, conteudo):

    validar_chave(chave)

    chave_recuperada = recuperar_chave(
        conteudo
    )

    if chave_recuperada != chave:

        return False

    texto = "Validacao da chave protegida"

    criptografado = criptografar_texto(
        texto,
        chave
    )

    recuperado = descriptografar_texto(
        criptografado,
        chave_recuperada
    )

    return recuperado == texto


def main():

    print(
        "\n=== ARMAZENAMENTO PROTEGIDO "
        "DA CHAVE ===\n"
    )

    chave = gerar_chave()

    print(
        "Chave descartável criada."
    )

    print(
        f"Tamanho original: "
        f"{len(chave)} bytes"
    )

    protegido = proteger_chave(chave)

    print(
        f"Tamanho protegido: "
        f"{len(protegido)} bytes"
    )

    print(
        f"Formato DPAPI identificado: "
        f"{chave_esta_protegida(protegido)}"
    )

    print(
        f"Conteúdo diferente do original: "
        f"{protegido != chave}"
    )

    recuperado = recuperar_chave(
        protegido
    )

    print(
        f"Chave original recuperada: "
        f"{recuperado == chave}"
    )

    resultado = validar_protecao(
        chave,
        protegido
    )

    print(
        f"Criptografia funcional: "
        f"{resultado}"
    )

    if not resultado:

        raise RuntimeError(
            "Falha na validação."
        )

    print(
        "\nNenhum arquivo persistente modificado."
    )

    print(
        "Teste concluído com sucesso."
    )


if __name__ == "__main__":

    main()

