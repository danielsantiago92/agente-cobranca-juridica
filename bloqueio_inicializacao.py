
from estado_instalacao import (
    consultar_estado_instalacao
)


def verificar_inicializacao(
    *,
    inicializacao_autorizada=False
):

    if inicializacao_autorizada is not True:

        raise PermissionError(
            "Inicializacao nao autorizada."
        )

    try:

        estado = consultar_estado_instalacao()

    except (ValueError, RuntimeError, OSError) as erro:

        raise RuntimeError(
            "Falha no diagnostico da instalacao. "
            "Inicializacao bloqueada."
        ) from erro

    if estado == "INSTALACAO_EXISTENTE":

        raise PermissionError(
            "Instalacao anterior detectada. "
            "Utilize o procedimento de recuperacao."
        )

    if estado == "INDETERMINADA":

        raise PermissionError(
            "Estado da instalacao indeterminado. "
            "Inicializacao bloqueada."
        )

    if estado != "SEM_EVIDENCIAS":

        raise RuntimeError(
            "Estado de instalacao desconhecido. "
            "Inicializacao bloqueada."
        )

    return True

