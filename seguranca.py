
from argon2 import PasswordHasher

from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
    InvalidHashError
)

GERENCIADOR_SENHAS = PasswordHasher()

def gerar_hash_senha(senha):

    if len(senha) < 12:

        raise ValueError(
            "A senha deve possuir pelo menos "
            "12 caracteres."
        )

    return GERENCIADOR_SENHAS.hash(senha)

def verificar_senha(senha, hash_armazenado):

    try:

        return GERENCIADOR_SENHAS.verify(
            hash_armazenado,
            senha
        )

    except (
        VerifyMismatchError,
        VerificationError,
        InvalidHashError
    ):

        return False

def main():

    from getpass import getpass

    print("\n=== TESTE DE SEGURANCA ===\n")

    senha = getpass(
        "Crie uma senha de teste: "
    )

    hash_senha = gerar_hash_senha(senha)

    print("\nHash gerado com sucesso!")

    confirmacao = getpass(
        "\nDigite novamente a senha: "
    )

    resultado = verificar_senha(
        confirmacao,
        hash_senha
    )

    if resultado:

        print("Senha correta!")

    else:

        print("Senha incorreta!")

if __name__ == "__main__":

    main()

    