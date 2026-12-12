
from pathlib import Path
from tempfile import TemporaryDirectory

from criptografia import gerar_chave

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade,
    validar_identidade
)

def main():

    print(
        "\n=== TESTE DE IDENTIDADE ===\n"
    )

    with TemporaryDirectory() as pasta:

        raiz = Path(pasta)

        original = raiz / "original.rec"

        diferente = raiz / "diferente.rec"

        senha = "SenhaFicticiaIdentidade2026!"

        chave_original = gerar_chave()

        outra_chave = gerar_chave()

        original.write_bytes(
            proteger_chave_recuperacao(
                chave_original,
                senha
            )
        )

        diferente.write_bytes(
            proteger_chave_recuperacao(
                outra_chave,
                senha
            )
        )

        identidade = calcular_identidade(
            original
        )

        print(
            "Identidade SHA-256:"
        )

        print(identidade)

        print(
            "\nQuantidade de caracteres:",
            len(identidade)
        )

        print(
            "Arquivo original:",
            validar_identidade(
                original,
                identidade
            )
        )

        print(
            "Arquivo diferente:",
            validar_identidade(
                diferente,
                identidade
            )
        )

        print(
            "\nArquivos temporários serão removidos."
        )

if __name__ == "__main__":

    main()


    