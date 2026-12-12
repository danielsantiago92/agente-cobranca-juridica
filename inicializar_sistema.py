
from banco_dados import (
    _reservar_arquivo_banco,
    conectar_banco_existente
)

from bloqueio_inicializacao import (
    verificar_inicializacao
)

from controle_inicializacao import (
    controlar_inicializacao
)

from gerenciar_chaves import (
    _criar_chave_protegida,
    validar_chave_protegida
)

from registro_instalacao import (
    consultar_estado_registro
)

from criar_tabelas import (
    criar_estrutura
)

from usuarios import (
    criar_tabela_usuarios
)

from registro_instalacao import (
    exigir_criptografia_permanente
)

from persistencia_protegida import (
    consultar_versao_criptografia
)


TABELAS_OBRIGATORIAS = frozenset({
    "clientes",
    "contratos",
    "parcelas",
    "pagamentos",
    "cobrancas",
    "usuarios"
})


def validar_estrutura(conexao):

    registros = conexao.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
    """).fetchall()

    tabelas = {
        registro["name"]
        for registro in registros
    }

    if not TABELAS_OBRIGATORIAS.issubset(
        tabelas
    ):

        raise RuntimeError(
            "Estrutura do banco incompleta."
        )

    integridade = conexao.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    if [linha[0] for linha in integridade] != ["ok"]:

        raise RuntimeError(
            "Falha na integridade do banco."
        )

    inconsistencias = conexao.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if inconsistencias:

        raise RuntimeError(
            "Inconsistencia nas chaves estrangeiras."
        )

    return True


def inicializar_sistema(
    *,
    inicializacao_autorizada=False
):

    verificar_inicializacao(
        inicializacao_autorizada=(
            inicializacao_autorizada
        )
    )

    with controlar_inicializacao(
        inicializacao_autorizada=(
            inicializacao_autorizada
        )
    ):

        _criar_chave_protegida(
            inicializacao_autorizada=True
        )

        _reservar_arquivo_banco()

        conexao = conectar_banco_existente()

        try:

            conexao.execute(
                "BEGIN IMMEDIATE"
            )

            criar_estrutura(conexao)

            criar_tabela_usuarios(conexao)

            conexao.execute("""
                CREATE TABLE seguranca_dados (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    versao INTEGER NOT NULL CHECK (versao = 1)
                )
            """)

            conexao.execute("""
                INSERT INTO seguranca_dados (id, versao)
                VALUES (1, 1)
            """)

            validar_estrutura(conexao)

            if consultar_versao_criptografia(conexao) != 1:

                raise RuntimeError(
                    "Criptografia nao inicializada."
                )

            if consultar_estado_registro() != "VALIDO":

                raise RuntimeError(
                    "Registro de instalacao invalido."
                )

            if not validar_chave_protegida():

                raise RuntimeError(
                    "Falha na validacao da chave."
                )

            exigir_criptografia_permanente(
               operacao_autorizada=True
             )
            conexao.commit()

        except BaseException:

            conexao.rollback()

            raise

        finally:

            conexao.close()

    return "INSTALACAO_CONCLUIDA"
