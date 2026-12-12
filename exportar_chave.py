
import os

from pathlib import Path
from getpass import getpass

from gerenciar_chaves import (
    carregar_chave_mestra,
    obter_pasta_seguranca
)

from recuperacao_chave import (
    validar_senha_recuperacao,
    proteger_chave_recuperacao,
    recuperar_chave_protegida
)

def obter_pasta_recuperacao():

    return (
        obter_pasta_seguranca()
        / "recuperacao"
    )

def obter_caminho_recuperacao():

    return (
        obter_pasta_recuperacao()
        / "chave_recuperacao.rec"
    )

def exportar_chave(senha):

    validar_senha_recuperacao(senha)

    arquivo = obter_caminho_recuperacao()

    if arquivo.exists():

        raise FileExistsError(
            "Já existe uma cópia de recuperação."
        )

    chave = carregar_chave_mestra()

    protegido = proteger_chave_recuperacao(
        chave,
        senha
    )

    recuperado = recuperar_chave_protegida(
        protegido,
        senha
    )

    if recuperado != chave:

        raise RuntimeError(
            "Falha na validação da chave."
        )

    arquivo.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    criado = False

    try:

        with arquivo.open("xb") as destino:

            criado = True

            destino.write(protegido)

            destino.flush()

            os.fsync(destino.fileno())

        if not verificar_recuperacao(
            arquivo,
            senha
        ):

            raise RuntimeError(
                "Falha na validação do arquivo."
            )

    except Exception:

        if criado:

            arquivo.unlink(
                missing_ok=True
            )

        raise

    return arquivo

def verificar_recuperacao(
    arquivo,
    senha
):

    arquivo = Path(arquivo)

    if not arquivo.is_file():

        raise FileNotFoundError(
            "Arquivo de recuperação não encontrado."
        )

    conteudo = arquivo.read_bytes()

    recuperado = recuperar_chave_protegida(
        conteudo,
        senha
    )

    original = carregar_chave_mestra()

    return recuperado == original

def main():

    print(
        "\n=== EXPORTACAO SEGURA DA CHAVE ===\n"
    )

    arquivo = obter_caminho_recuperacao()

    if arquivo.exists():

        print(
            "Cópia de recuperação existente."
        )

        print(
            "Nenhum arquivo será sobrescrito."
        )

        senha = getpass(
            "Senha de recuperação: "
        )

        if not verificar_recuperacao(
            arquivo,
            senha
        ):

            raise RuntimeError(
                "A chave recuperada não corresponde "
                "à chave mestra."
            )

        print(
            "Cópia de recuperação validada."
        )

        return

    print(
        "Será criada uma cópia criptografada "
        "da chave mestra."
    )

    confirmacao = input(
        "Digite EXPORTAR para continuar: "
    ).strip()

    if confirmacao != "EXPORTAR":

        print("Operação cancelada.")

        return

    senha = getpass(
        "Crie uma senha de recuperação: "
    )

    repetir_senha = getpass(
        "Confirme a senha: "
    )

    if senha != repetir_senha:

        print("As senhas não coincidem.")

        return

    validar_senha_recuperacao(senha)

    arquivo = exportar_chave(senha)

    print(
        "\nCópia de recuperação criada."
    )

    print(
        f"Local: {arquivo}"
    )

    print(
        f"Tamanho: {arquivo.stat().st_size} bytes"
    )

    print(
        "Chave recuperada e validada."
    )

    print(
        "Chave mestra original preservada."
    )

    print(
        "Nenhuma senha foi gravada no arquivo."
    )

    print(
        "\nOperação concluída com sucesso."
    )

if __name__ == "__main__":

    try:

        main()

    except (
        ValueError,
        RuntimeError,
        OSError
    ) as erro:

        print(
            "\nNão foi possível concluir "
            "a operação de recuperação."
        )

        print(
            f"Tipo do erro: {type(erro).__name__}"
        )

        print(
            f"Detalhes: {erro}"
        )

        raise SystemExit(1)

    