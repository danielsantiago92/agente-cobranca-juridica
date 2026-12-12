import re

from persistencia_protegida import (
    preparar_gravacao,
    preparar_leitura
)

from banco_dados import conectar

def consultar_clientes(conexao):

    registros = conexao.execute("""
        SELECT
            id_cliente,
            nome,
            telefone,
            email,
            contato_verificado,
            ativo,
            cobranca_bloqueada
        FROM clientes
    """).fetchall()

    clientes = preparar_leitura(
        conexao,
        registros
    )

    return sorted(
        clientes,
        key=lambda cliente: cliente["nome"]
    )


def normalizar_telefone(telefone):

    telefone = telefone.strip()

    if not telefone:

        return None

    if not re.fullmatch(
        r"[0-9+()\s-]+",
        telefone
    ):

        raise ValueError("Telefone inválido.")

    numero = re.sub(r"\D", "", telefone)

    if len(numero) in (10, 11):

        numero = "55" + numero

    if not re.fullmatch(
        r"55[1-9][0-9]{9,10}",
        numero
    ):

        raise ValueError("Telefone inválido.")

    return "+" + numero

def validar_email(email):

    email = email.strip()

    if not email:

        return None

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):

        raise ValueError("E-mail inválido.")

    return email

def atualizar_contatos(
    conexao,
    id_cliente,
    telefone,
    email,
    verificado
):

    telefone = normalizar_telefone(telefone)

    email = validar_email(email)

    if verificado and not telefone and not email:

        raise ValueError(
            "Cadastre pelo menos um contato."
        )

    protegido = preparar_gravacao(
        conexao,
        {
            "telefone": telefone,
            "email": email
        }
    )

    cursor = conexao.execute("""
        UPDATE clientes

        SET telefone = ?,
            email = ?,
            contato_verificado = ?

        WHERE id_cliente = ?

    """, (
        protegido["telefone"],
        protegido["email"],
        int(bool(verificado)),
        id_cliente
    ))

    if cursor.rowcount == 0:

        raise ValueError("Cliente não encontrado.")

    return "Contatos atualizados com sucesso!"

def main():

    conexao = conectar()

    try:

        clientes = consultar_clientes(conexao)

        print("\n=== CLIENTES CADASTRADOS ===\n")

        for cliente in clientes:

            print("=" * 50)

            print("ID:", cliente["id_cliente"])

            print("Nome:", cliente["nome"])

            print(
                "Telefone:",
                cliente["telefone"] or "Não cadastrado"
            )

            print(
                "E-mail:",
                cliente["email"] or "Não cadastrado"
            )

            print(
                "Contato verificado:",
                "Sim" if cliente["contato_verificado"]
                else "Não"
            )

        print("\nTotal de clientes:", len(clientes))

    finally:

        conexao.close()

if __name__ == "__main__":

    main()

    