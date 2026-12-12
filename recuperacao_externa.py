
import os
import hashlib

from pathlib import Path
from getpass import getpass

from exportar_chave import (
    obter_caminho_recuperacao,
    verificar_recuperacao
)


def obter_pasta_onedrive():

    caminho = os.environ.get("OneDrive")

    if not caminho:

        raise RuntimeError(
            "OneDrive não encontrado."
        )

    pasta = Path(caminho)

    if not pasta.is_dir():

        raise FileNotFoundError(
            "Pasta do OneDrive não encontrada."
        )

    return pasta


def obter_caminho_externo():

    return (
        obter_pasta_onedrive()
        / "AgenteCobranca_Seguranca"
        / "chave_recuperacao.rec"
    )


def calcular_hash(arquivo):

    arquivo = Path(arquivo)

    return hashlib.sha256(
        arquivo.read_bytes()
    ).hexdigest()


def comparar_arquivos(origem, destino):

    return (
        calcular_hash(origem)
        == calcular_hash(destino)
    )


def copiar_recuperacao(senha):

    origem = obter_caminho_recuperacao()

    destino = obter_caminho_externo()

    if not origem.is_file():

        raise FileNotFoundError(
            "Cópia local não encontrada."
        )

    if origem.resolve() == destino.resolve():

        raise ValueError(
            "Origem e destino são iguais."
        )

    if destino.exists():

        raise FileExistsError(
            "Cópia externa já existente."
        )

    if not verificar_recuperacao(
        origem,
        senha
    ):

        raise RuntimeError(
            "Cópia local inválida."
        )

    destino.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    criado = False

    try:

        with destino.open("xb") as arquivo:

            criado = True

            arquivo.write(
                origem.read_bytes()
            )

            arquivo.flush()

            os.fsync(
                arquivo.fileno()
            )

        if not comparar_arquivos(
            origem,
            destino
        ):

            raise RuntimeError(
                "Arquivos diferentes."
            )

        if not verificar_recuperacao(
            destino,
            senha
        ):

            raise RuntimeError(
                "Falha na recuperação externa."
            )

    except Exception:

        if criado:

            destino.unlink(
                missing_ok=True
            )

        raise

    return destino


def main():

    print(
        "\n=== RECUPERACAO EXTERNA ONEDRIVE ===\n"
    )

    origem = obter_caminho_recuperacao()

    destino = obter_caminho_externo()

    if destino.exists():

        print(
            "Cópia externa existente."
        )

        senha = getpass(
            "Senha de recuperação: "
        )

        if not verificar_recuperacao(
            destino,
            senha
        ):

            raise RuntimeError(
                "Cópia externa inválida."
            )

        print(
            "Chave recuperada corretamente."
        )

        print(
            "Nenhum arquivo sobrescrito."
        )

        return

    print(
        "Será copiada apenas a chave "
        "de recuperação criptografada."
    )

    confirmacao = input(
        "Digite COPIAR para continuar: "
    ).strip()

    if confirmacao != "COPIAR":

        print("Operação cancelada.")

        return

    senha = getpass(
        "Senha de recuperação: "
    )

    arquivo = copiar_recuperacao(senha)

    print(
        "\nCópia externa criada."
    )

    print(
        f"Local: {arquivo}"
    )

    print(
        f"Tamanho: "
        f"{arquivo.stat().st_size} bytes"
    )

    print(
        f"Integridade SHA-256: "
        f"{comparar_arquivos(origem, arquivo)}"
    )

    print(
        "Chave recuperada corretamente."
    )

    print(
        "Chave mestra original preservada."
    )

    print(
        "Sincronização na nuvem ainda "
        "precisa ser confirmada."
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
            f"Falha na operação: "
            f"{type(erro).__name__}"
        )

        raise SystemExit(1)

