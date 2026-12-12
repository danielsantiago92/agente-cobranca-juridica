
import os

from contextlib import contextmanager
from datetime import datetime, timezone

from gerenciar_chaves import (
    obter_pasta_seguranca
)


def obter_caminho_bloqueio():

    return (
        obter_pasta_seguranca().parent
        / "inicializacao.lock"
    )


def bloqueio_inicializacao_existe():

    arquivo = obter_caminho_bloqueio()

    try:

        arquivo.lstat()

        return True

    except FileNotFoundError:

        return False


@contextmanager
def controlar_inicializacao(
    *,
    inicializacao_autorizada=False
):

    if inicializacao_autorizada is not True:

        raise PermissionError(
            "Inicializacao nao autorizada."
        )

    arquivo = obter_caminho_bloqueio()

    arquivo.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    try:

        destino = arquivo.open(
            "x",
            encoding="utf-8"
        )

    except FileExistsError as erro:

        raise PermissionError(
            "Inicializacao em andamento "
            "ou interrompida. "
            "Revisao humana necessaria."
        ) from erro

    with destino:

        destino.write(
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        destino.flush()

        os.fsync(
            destino.fileno()
        )

    try:

        yield

    except BaseException:

        # Preserva o bloqueio quando
        # a inicializacao falhar.

        raise

    else:

        # Remove o bloqueio somente
        # apos a conclusao normal.

        arquivo.unlink()

