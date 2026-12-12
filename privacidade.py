
import re


def mascarar_nome(nome):

    if not nome:

        return ""

    partes = nome.strip().split()

    return " ".join(
        parte[0].upper() + "***"
        for parte in partes
    )


def mascarar_cpf(cpf):

    if not cpf:

        return ""

    numeros = re.sub(
        r"\D",
        "",
        str(cpf)
    )

    if len(numeros) != 11:

        return "***"

    return (
        "***.***."
        + numeros[6:9]
        + "-**"
    )


def mascarar_telefone(telefone):

    if not telefone:

        return ""

    numeros = re.sub(
        r"\D",
        "",
        str(telefone)
    )

    if len(numeros) < 10:

        return "***"

    return "***" + numeros[-4:]


def mascarar_email(email):

    if not email:

        return ""

    email = email.strip()

    if email.count("@") != 1:

        return "***"

    usuario, dominio = email.split("@")

    if not usuario or not dominio:

        return "***"

    return usuario[0] + "***@***"


def proteger_cliente(cliente):

    protegido = dict(cliente)

    campos = {
        "nome": mascarar_nome,
        "cpf": mascarar_cpf,
        "telefone": mascarar_telefone,
        "email": mascarar_email
    }

    for campo, funcao in campos.items():

        if campo in protegido:

            protegido[campo] = funcao(
                protegido[campo]
            )

    return protegido


def main():

    cliente = {
        "id_cliente": 1,
        "nome": "João Silva",
        "cpf": "123.456.789-00",
        "telefone": "+55 21 99999-1234",
        "email": "joao@example.com"
    }

    protegido = proteger_cliente(cliente)

    print("\n=== PROTEÇÃO DE DADOS ===")

    for campo, valor in protegido.items():

        print(f"{campo}: {valor}")

    print("\nMascaramento concluído!")


if __name__ == "__main__":

    main()

