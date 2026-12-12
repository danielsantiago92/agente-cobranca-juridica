
import hmac

from pathlib import Path
from getpass import getpass

from gerenciar_chaves import (
    obter_caminho_chave,
    consultar_estado_armazenamento,
    carregar_chave_protegida
)

from armazenamento_chave import (
    validar_chave
)


from identidade_recuperacao import (
    ler_conteudo_recuperacao,
    calcular_identidade_conteudo
)

from recuperacao_chave import (
    recuperar_chave_protegida
)


def registrar_identidade(
    arquivo,
    senha
):

    arquivo = Path(arquivo)

    estado = consultar_estado_armazenamento()

    if estado == "LEGADO":

        chave_original = (
            obter_caminho_chave().read_bytes()
        )

        validar_chave(chave_original)

    elif estado == "DPAPI":

        chave_original = (
            carregar_chave_protegida()
        )

    else:

        raise RuntimeError(
            "Chave mestra indisponível."
        )

    conteudo = ler_conteudo_recuperacao(
        arquivo
    )

    chave_recuperada = (
        recuperar_chave_protegida(
            conteudo,
            senha
        )
    )

    validar_chave(chave_recuperada)

    if not hmac.compare_digest(
        chave_original,
        chave_recuperada
    ):

        raise ValueError(
            "A recuperação não corresponde "
            "à chave mestra."
        )

    return calcular_identidade_conteudo(
        conteudo
    )


def main():

    print(
        "\n=== REGISTRO DE IDENTIDADE ===\n"
    )

    caminho = input(
        "Caminho da recuperação: "
    ).strip().strip('"')

    senha = getpass(
        "Senha de recuperação: "
    )

    identidade = registrar_identidade(
        caminho,
        senha
    )

    print(
        "\nCópia de recuperação validada."
    )

    print(
        "Correspondência com a chave mestra: True"
    )

    print(
        "\nIdentidade SHA-256:"
    )

    print(identidade)

    print(
        "\nQuantidade de caracteres:",
        len(identidade)
    )

    print(
        "\nGuarde a identidade em um "
        "local independente e confiável."
    )

    print(
        "Chave mestra preservada."
    )

    print(
        "Registro concluído com sucesso."
    )


if __name__ == "__main__":

    try:

        main()

    except (
        ValueError,
        RuntimeError,
        OSError
    ) as erro:

        print(
            f"Falha no registro: "
            f"{type(erro).__name__}"
        )

        raise SystemExit(1)


