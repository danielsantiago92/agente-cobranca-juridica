from dados_protegidos import (
    proteger_registro,
    recuperar_registro
)

from gerenciar_chaves import carregar_chave_mestra


VERSAO_CRIPTOGRAFIA = 1


def consultar_versao_criptografia(conexao):

    tabela = conexao.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name = 'seguranca_dados'
    """).fetchone()

    if tabela is None:
        return 0

    registro = conexao.execute("""
        SELECT versao
        FROM seguranca_dados
        WHERE id = 1
    """).fetchone()

    if registro is None:
        raise RuntimeError(
            "Estado da criptografia indeterminado."
        )

    versao = registro[0]

    if versao != VERSAO_CRIPTOGRAFIA:
        raise RuntimeError(
            "Versão de criptografia desconhecida."
        )

    return versao


def preparar_gravacao(conexao, registro):

    versao = consultar_versao_criptografia(
        conexao
    )

    if versao == 0:
        return dict(registro)

    return proteger_registro(registro)


def preparar_leitura(conexao, registros):

    versao = consultar_versao_criptografia(
        conexao
    )

    if versao == 0:
        return [
            dict(registro)
            for registro in registros
        ]

    chave = carregar_chave_mestra()

    return [
        recuperar_registro(
            registro,
            chave=chave
        )
        for registro in registros
    ]

def exigir_banco_protegido(conexao):

    from registro_instalacao import (
        consultar_versao_obrigatoria
    )

    if consultar_versao_obrigatoria() != VERSAO_CRIPTOGRAFIA:

        raise PermissionError(
            "Controle obrigatorio de criptografia ausente."
        )

    if consultar_versao_criptografia(conexao) != VERSAO_CRIPTOGRAFIA:

        raise PermissionError(
            "Banco legado nao autorizado."
        )

    return True

