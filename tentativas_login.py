
from datetime import datetime, timedelta, timezone


LIMITE_TENTATIVAS = 5

MINUTOS_BLOQUEIO = 15


def criar_tabela_tentativas(conexao):

    conexao.execute("""
        CREATE TABLE IF NOT EXISTS tentativas_login (

            usuario TEXT PRIMARY KEY,

            tentativas INTEGER NOT NULL DEFAULT 0,

            bloqueado_ate TEXT

        )
    """)


def verificar_bloqueio(conexao, usuario):

    usuario = usuario.strip().lower()

    registro = conexao.execute("""
        SELECT tentativas, bloqueado_ate

        FROM tentativas_login

        WHERE usuario = ?

    """, (usuario,)).fetchone()

    if registro is None:

        return False

    if not registro["bloqueado_ate"]:

        return False

    agora = datetime.now(timezone.utc)

    bloqueado_ate = datetime.fromisoformat(
        registro["bloqueado_ate"]
    )

    if agora < bloqueado_ate:

        return True

    limpar_tentativas(conexao, usuario)

    return False


def registrar_falha(conexao, usuario):

    usuario = usuario.strip().lower()

    if verificar_bloqueio(conexao, usuario):

        return LIMITE_TENTATIVAS

    conexao.execute("""
        INSERT INTO tentativas_login (
            usuario,
            tentativas
        )

        VALUES (?, 1)

        ON CONFLICT(usuario)

        DO UPDATE SET
            tentativas = tentativas + 1

    """, (usuario,))

    registro = conexao.execute("""
        SELECT tentativas

        FROM tentativas_login

        WHERE usuario = ?

    """, (usuario,)).fetchone()

    tentativas = registro["tentativas"]

    if tentativas >= LIMITE_TENTATIVAS:

        bloqueado_ate = (
            datetime.now(timezone.utc)
            + timedelta(
                minutes=MINUTOS_BLOQUEIO
            )
        )

        conexao.execute("""
            UPDATE tentativas_login

            SET bloqueado_ate = ?

            WHERE usuario = ?

        """, (
            bloqueado_ate.isoformat(),
            usuario
        ))

    return tentativas


def limpar_tentativas(conexao, usuario):

    usuario = usuario.strip().lower()

    conexao.execute("""
        DELETE FROM tentativas_login

        WHERE usuario = ?

    """, (usuario,))

