from diagnostico_seguranca import (
    diagnosticar_seguranca
)


def avaliar_recuperacao():

    diagnostico = diagnosticar_seguranca()

    if diagnostico != (
        "POSSIVEL_INICIALIZACAO_INCOMPLETA"
    ):

        raise PermissionError(
            "Diagnostico incompativel com "
            "a inicializacao incompleta."
        )

    return {
        "diagnostico": diagnostico,
        "nova_chave_autorizada": False,
        "exclusao_registro_autorizada": False,
        "revisao_humana_necessaria": True,
        "status": "RECUPERACAO_BLOQUEADA"
    }


def main():

    print(
        "\n=== RECUPERACAO DA INICIALIZACAO ===\n"
    )

    resultado = avaliar_recuperacao()

    print(
        f"Diagnostico: {resultado['diagnostico']}"
    )

    print(
        f"Status: {resultado['status']}"
    )

    print(
        "\nRegistro de instalacao preservado."
    )

    print(
        "Geracao de nova chave bloqueada."
    )

    print(
        "Revisao humana necessaria."
    )

    print(
        "Investigue a existencia de copias "
        "confiaveis da chave original."
    )

    print(
        "\nNenhum arquivo foi modificado."
    )

    return 1


if __name__ == "__main__":

    try:

        raise SystemExit(main())

    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError
    ) as erro:

        print(
            "Operacao bloqueada: "
            f"{type(erro).__name__}"
        )

        raise SystemExit(1)
    