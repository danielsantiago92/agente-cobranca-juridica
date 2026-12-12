
from pathlib import Path
from tempfile import TemporaryDirectory

from criptografia import gerar_chave

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade
)

from restaurar_chave import (
    carregar_recuperacao_validada
)

def main():

    print(
        "\n=== TESTE DE RECUPERACAO VALIDADA ===\n"
    )

    with TemporaryDirectory() as pasta:

        raiz = Path(pasta)

        arquivo = raiz / "recuperacao.rec"

        chave = gerar_chave()

        senha = "SenhaFicticiaValidacao2026!"

        conteudo = proteger_chave_recuperacao(
            chave,
            senha
        )

        arquivo.write_bytes(
            conteudo
        )

        identidade = calcular_identidade(
            arquivo
        )

        recuperada = (
            carregar_recuperacao_validada(
                arquivo,
                senha,
                identidade
            )
        )

        print(
            "Chave recuperada corretamente:",
            recuperada == chave
        )

        try:

            carregar_recuperacao_validada(
                arquivo,
                senha,
                "0" * 64
            )

        except ValueError:

            print(
                "Identidade incorreta bloqueada: True"
            )

        else:

            raise AssertionError(
                "Identidade incorreta aceita."
            )

        try:

            carregar_recuperacao_validada(
                arquivo,
                "SenhaIncorretaFicticia2026!",
                identidade
            )

        except ValueError:

            print(
                "Senha incorreta bloqueada: True"
            )

        else:

            raise AssertionError(
                "Senha incorreta aceita."
            )

        alterado = bytearray(
            conteudo
        )

        alterado[-1] ^= 1

        arquivo.write_bytes(
            bytes(alterado)
        )

        try:

            carregar_recuperacao_validada(
                arquivo,
                senha,
                identidade
            )

        except ValueError:

            print(
                "Arquivo alterado bloqueado: True"
            )

        else:

            raise AssertionError(
                "Arquivo alterado aceito."
            )

        print(
            "\nArquivos temporários serão removidos."
        )

    print(
        "Demonstração concluída."
    )

if __name__ == "__main__":

    main()

    