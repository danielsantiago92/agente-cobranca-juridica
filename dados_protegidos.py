from criptografia import (
    criptografar_texto,
    descriptografar_texto
)

from gerenciar_chaves import carregar_chave_mestra


CAMPOS_PROTEGIDOS = frozenset({
    "nome",
    "telefone",
    "email",
    "mensagem"
})


def proteger_valor(valor, chave):

    if valor is None:
        return None

    return criptografar_texto(valor, chave)


def recuperar_valor(valor, chave):

    if valor is None:
        return None

    return descriptografar_texto(valor, chave)


def proteger_registro(registro, *, chave=None):

    resultado = dict(registro)

    if chave is None:
        chave = carregar_chave_mestra()

    for campo in CAMPOS_PROTEGIDOS:

        if campo in resultado:

            resultado[campo] = proteger_valor(
                resultado[campo],
                chave
            )

    return resultado


def recuperar_registro(registro, *, chave=None):

    resultado = dict(registro)

    if chave is None:
        chave = carregar_chave_mestra()

    for campo in CAMPOS_PROTEGIDOS:

        if campo in resultado:

            resultado[campo] = recuperar_valor(
                resultado[campo],
                chave
            )

    return resultado

