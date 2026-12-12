
import json

CATEGORIAS_PERMITIDAS = frozenset({
    "RECENTE",
    "INTERMEDIARIO",
    "PROLONGADO"
})

CAMPOS_PERMITIDOS = frozenset({
    "categoria_atraso"
})

def classificar_atraso(dias_atraso):

    if type(dias_atraso) is not int:

        raise ValueError(
            "Dias de atraso deve ser um número inteiro."
        )

    if dias_atraso <= 0:

        raise ValueError(
            "A parcela precisa estar vencida."
        )

    if dias_atraso <= 7:

        return "RECENTE"

    if dias_atraso <= 30:

        return "INTERMEDIARIO"

    return "PROLONGADO"

def preparar_contexto_ia(dias_atraso):

    contexto = {
        "categoria_atraso": classificar_atraso(
            dias_atraso
        )
    }

    validar_contexto_ia(contexto)

    return contexto

def validar_contexto_ia(contexto):

    if not isinstance(contexto, dict):

        raise ValueError(
            "Contexto inválido."
        )

    if set(contexto) != CAMPOS_PERMITIDOS:

        raise ValueError(
            "Contexto contém campos não autorizados "
            "ou campos obrigatórios ausentes."
        )

    categoria = contexto["categoria_atraso"]

    if not isinstance(categoria, str):

        raise ValueError(
            "Tipo de categoria inválido."
        )

    if categoria not in CATEGORIAS_PERMITIDAS:

        raise ValueError(
            "Categoria de atraso não autorizada."
        )

    return True

def serializar_contexto_ia(contexto):

    validar_contexto_ia(contexto)

    return json.dumps(
        contexto,
        ensure_ascii=False
    )

def main():

    print("\n=== PROTEÇÃO DE DADOS DA IA ===")

    for dias in (3, 15, 45):

        contexto = preparar_contexto_ia(dias)

        mensagem = serializar_contexto_ia(
            contexto
        )

        print(f"\nDias de atraso: {dias}")

        print(f"Contexto permitido: {mensagem}")

    print("\n=== TESTE DE SEGURANÇA ===")

    contexto_inseguro = {
        "categoria_atraso": "RECENTE",
        "nome": "Cliente Teste",
        "saldo_centavos": 300000
    }

    try:

        serializar_contexto_ia(
            contexto_inseguro
        )

    except ValueError as erro:

        print(f"Envio bloqueado: {erro}")

    print("\nTeste concluído!")

if __name__ == "__main__":

    main()

    