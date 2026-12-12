from gerenciar_chaves import (
    consultar_estado_armazenamento
)

from estado_instalacao import (
    investigar_instalacao,
    classificar_instalacao
)

from registro_instalacao import (
    consultar_estado_registro
)

from estado_instalacao import (
    EVIDENCIAS_OBRIGATORIAS
)


from controle_inicializacao import (
    bloqueio_inicializacao_existe
)


def identificar_inicializacao_incompleta(
    evidencias
):

    if not isinstance(evidencias, dict):

        return False

    if set(evidencias) != EVIDENCIAS_OBRIGATORIAS:

        return False

    if evidencias["registro_instalacao"] is not True:

        return False

    demais_evidencias = (
        EVIDENCIAS_OBRIGATORIAS
        - {"registro_instalacao"}
    )

    return all(
        evidencias[campo] is False
        for campo in demais_evidencias
    )




def diagnosticar_seguranca():

    try:

        bloqueio = bloqueio_inicializacao_existe()

    except OSError:

        return "BLOQUEIO_INACESSIVEL"

    if bloqueio is True:

        return "INICIALIZACAO_BLOQUEADA"

    if bloqueio is not False:

        return "DIAGNOSTICO_INDETERMINADO"

    estado_chave = (
        consultar_estado_armazenamento()
    )

    evidencias = investigar_instalacao()

    estado_instalacao = (
        classificar_instalacao(
            evidencias
        )
    )

    estado_registro = (
        consultar_estado_registro()
    )

    if estado_chave not in (
        "AUSENTE",
        "LEGADO",
        "DPAPI"
    ):

        raise RuntimeError(
            "Estado da chave desconhecido."
        )

    if estado_instalacao not in (
        "SEM_EVIDENCIAS",
        "INSTALACAO_EXISTENTE",
        "INDETERMINADA"
    ):

        raise RuntimeError(
            "Estado da instalacao desconhecido."
        )

    if estado_registro not in (
        "AUSENTE",
        "VALIDO",
        "INVALIDO",
        "INACESSIVEL"
    ):

        raise RuntimeError(
            "Estado do registro desconhecido."
        )

    if estado_registro == "INVALIDO":

        return "REGISTRO_INVALIDO"

    if estado_registro == "INACESSIVEL":

        return "REGISTRO_INACESSIVEL"

    if not isinstance(evidencias, dict):

        return "DIAGNOSTICO_INDETERMINADO"

    chave_detectada = evidencias.get(
        "chave_mestra"
    )

    registro_detectado = evidencias.get(
        "registro_instalacao"
    )

    chave_esperada = (
        estado_chave != "AUSENTE"
    )

    registro_esperado = (
        estado_registro == "VALIDO"
    )

    if (
        chave_detectada is not chave_esperada
        or
        registro_detectado is not registro_esperado
    ):

        return "EVIDENCIAS_INCONSISTENTES"

    if estado_chave == "DPAPI":

        if estado_registro == "AUSENTE":

            return "PROTEGIDA_SEM_REGISTRO"

        return "CHAVE_PROTEGIDA"

    if estado_chave == "LEGADO":

        return "MIGRACAO_NECESSARIA"

    if estado_instalacao == "INDETERMINADA":

        return "DIAGNOSTICO_INDETERMINADO"


    if estado_instalacao == "SEM_EVIDENCIAS":

        return "SEM_EVIDENCIAS_DE_INSTALACAO"

    if (
        estado_registro == "VALIDO"
        and
        identificar_inicializacao_incompleta(
            evidencias
        )
    ):

        return "POSSIVEL_INICIALIZACAO_INCOMPLETA"

    return "INSTALACAO_SEM_CHAVE"



def main():

    print(
        "\n=== DIAGNOSTICO DE SEGURANCA ===\n"
    )

    resultado = diagnosticar_seguranca()

    print(
        f"Diagnostico: {resultado}"
    )

    print(
        "\nNenhum arquivo foi modificado."
    )


if __name__ == "__main__":

    try:

        main()

    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError
    ) as erro:

        print(
            "Falha no diagnostico: "
            f"{type(erro).__name__}"
        )

        raise SystemExit(1)
