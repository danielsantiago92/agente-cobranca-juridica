
import win32crypt
import pywintypes


CRYPTPROTECT_UI_FORBIDDEN = 0x01


def proteger_dados(dados):

    if not isinstance(dados, bytes):

        raise TypeError(
            "Os dados precisam estar em bytes."
        )

    if not dados:

        raise ValueError(
            "Os dados não podem estar vazios."
        )

    try:

        return win32crypt.CryptProtectData(
            dados,
            "Agente de Cobranca Juridica",
            None,
            None,
            None,
            CRYPTPROTECT_UI_FORBIDDEN
        )

    except pywintypes.error:

        raise RuntimeError(
            "Não foi possível proteger os dados."
        ) from None


def recuperar_dados(dados_protegidos):

    if not isinstance(
        dados_protegidos,
        bytes
    ):

        raise TypeError(
            "Os dados precisam estar em bytes."
        )

    if not dados_protegidos:

        raise ValueError(
            "Os dados não podem estar vazios."
        )

    try:

        descricao, dados = (
            win32crypt.CryptUnprotectData(
                dados_protegidos,
                None,
                None,
                None,
                CRYPTPROTECT_UI_FORBIDDEN
            )
        )

        return dados

    except pywintypes.error:

        raise ValueError(
            "Não foi possível recuperar "
            "os dados protegidos."
        ) from None


def main():

    print(
        "\n=== PROTECAO WINDOWS DPAPI ===\n"
    )

    original = (
        "Informacao ficticia de teste"
        .encode("utf-8")
    )

    protegido = proteger_dados(
        original
    )

    recuperado = recuperar_dados(
        protegido
    )

    print(
        f"Tamanho original: "
        f"{len(original)} bytes"
    )

    print(
        f"Tamanho protegido: "
        f"{len(protegido)} bytes"
    )

    print(
        f"Conteudo alterado: "
        f"{original != protegido}"
    )

    print(
        f"Integridade preservada: "
        f"{original == recuperado}"
    )

    if original != recuperado:

        raise RuntimeError(
            "Falha na recuperacao dos dados."
        )

    print(
        "\n=== TESTE DE DADOS INVALIDOS ===\n"
    )

    try:

        recuperar_dados(
            b"dados_invalidos"
        )

    except ValueError:

        print(
            "Dados invalidos rejeitados."
        )

    else:

        raise RuntimeError(
            "Falha na validacao."
        )

    print(
        "\nTeste concluido com sucesso."
    )


if __name__ == "__main__":

    main()
