
import os
import base64

from cryptography.fernet import (
    Fernet,
    InvalidToken
)

from cryptography.hazmat.primitives.kdf.scrypt import (
    Scrypt
)

from criptografia import (
    gerar_chave,
    criar_criptografador
)

VERSAO = b"REC1"

TAMANHO_SALT = 16

MINIMO_SENHA = 16

def validar_senha_recuperacao(senha):

    if not isinstance(senha, str):

        raise TypeError(
            "A senha precisa ser um texto."
        )

    if len(senha) < MINIMO_SENHA:

        raise ValueError(
            "A senha precisa ter pelo menos "
            "16 caracteres."
        )

    if not senha.strip():

        raise ValueError(
            "Senha inválida."
        )

def derivar_chave(senha, salt):

    validar_senha_recuperacao(senha)

    if not isinstance(salt, bytes):

        raise TypeError(
            "Salt precisa estar em bytes."
        )

    if len(salt) != TAMANHO_SALT:

        raise ValueError(
            "Tamanho de salt inválido."
        )

    kdf = Scrypt(
        salt=salt,
        length=32,
        n=2**17,
        r=8,
        p=1
    )

    chave = kdf.derive(
        senha.encode("utf-8")
    )

    return base64.urlsafe_b64encode(
        chave
    )

def proteger_chave_recuperacao(
    chave_mestra,
    senha
):

    validar_senha_recuperacao(senha)

    criar_criptografador(
        chave_mestra
    )

    salt = os.urandom(
        TAMANHO_SALT
    )

    chave_derivada = derivar_chave(
        senha,
        salt
    )

    criptografador = Fernet(
        chave_derivada
    )

    conteudo = criptografador.encrypt(
        chave_mestra
    )

    return (
        VERSAO
        + salt
        + conteudo
    )

def recuperar_chave_protegida(
    conteudo,
    senha
):

    validar_senha_recuperacao(senha)

    if not isinstance(conteudo, bytes):

        raise TypeError(
            "O conteúdo precisa estar em bytes."
        )

    inicio = len(VERSAO)

    fim = inicio + TAMANHO_SALT

    if len(conteudo) <= fim:

        raise ValueError(
            "Conteúdo de recuperação inválido."
        )

    if not conteudo.startswith(VERSAO):

        raise ValueError(
            "Versão de recuperação inválida."
        )

    salt = conteudo[inicio:fim]

    dados = conteudo[fim:]

    chave_derivada = derivar_chave(
        senha,
        salt
    )

    criptografador = Fernet(
        chave_derivada
    )

    try:

        chave_mestra = (
            criptografador.decrypt(dados)
        )

        criar_criptografador(
            chave_mestra
        )

    except (InvalidToken, ValueError):

        raise ValueError(
            "Senha incorreta ou conteúdo "
            "de recuperação inválido."
        ) from None

    return chave_mestra

def main():

    print(
        "\n=== RECUPERACAO SEGURA DA CHAVE ===\n"
    )

    chave_original = gerar_chave()

    senha_teste = (
        "SenhaFicticiaApenasParaTeste2026!"
    )

    protegido = proteger_chave_recuperacao(
        chave_original,
        senha_teste
    )

    recuperado = recuperar_chave_protegida(
        protegido,
        senha_teste
    )

    print(
        f"Tamanho da chave original: "
        f"{len(chave_original)} bytes"
    )

    print(
        f"Tamanho do conteúdo protegido: "
        f"{len(protegido)} bytes"
    )

    print(
        f"Conteúdo alterado: "
        f"{protegido != chave_original}"
    )

    print(
        f"Chave recuperada corretamente: "
        f"{recuperado == chave_original}"
    )

    if recuperado != chave_original:

        raise RuntimeError(
            "Falha na recuperação da chave."
        )

    print(
        "\n=== TESTE DE SENHA INCORRETA ===\n"
    )

    try:

        recuperar_chave_protegida(
            protegido,
            "SenhaIncorretaParaTeste!"
        )

    except ValueError:

        print(
            "Senha incorreta rejeitada."
        )

    else:

        raise RuntimeError(
            "Falha na proteção da chave."
        )

    print(
        "\nTeste concluído com sucesso."
    )

if __name__ == "__main__":

    main()


    