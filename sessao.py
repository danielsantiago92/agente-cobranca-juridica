
from datetime import datetime, timedelta, timezone


MINUTOS_INATIVIDADE = 30

HORAS_SESSAO = 8


def iniciar_sessao(estado):

    agora = datetime.now(timezone.utc)

    estado["inicio_sessao"] = agora

    estado["ultima_atividade"] = agora


def registrar_atividade(estado):

    estado["ultima_atividade"] = (
        datetime.now(timezone.utc)
    )


def verificar_expiracao(estado):

    agora = datetime.now(timezone.utc)

    inicio = estado.get("inicio_sessao")

    ultima = estado.get("ultima_atividade")

    if inicio is None or ultima is None:

        return True

    if agora - inicio >= timedelta(
        hours=HORAS_SESSAO
    ):

        return True

    if agora - ultima >= timedelta(
        minutes=MINUTOS_INATIVIDADE
    ):

        return True

    return False


def encerrar_sessao(estado):

    estado.clear()
