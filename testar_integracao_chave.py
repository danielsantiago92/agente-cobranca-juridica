import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gerenciar_chaves import (
    obter_caminho_chave,
    criar_chave_protegida,
    carregar_chave_protegida,
    validar_chave_protegida,
    consultar_estado_armazenamento
)

from armazenamento_chave import (
    chave_esta_protegida
)


def main():

    print(
        "\n=== INTEGRACAO DO "
        "GERENCIAMENTO DE CHAVES ===\n"
    )

    
    with TemporaryDirectory() as pasta:

        raiz = Path(pasta)

        projeto = raiz / "projeto"

        onedrive = raiz / "onedrive"

        projeto.mkdir(
            parents=True,
            exist_ok=True
        )

        onedrive.mkdir(
            parents=True,
            exist_ok=True
        )

        with patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": pasta,
                "OneDrive": str(onedrive)
            }
        ), patch(
            "estado_instalacao.PASTA_PROJETO",
            projeto
        ):


            print(
                f"Estado inicial: "
                f"{consultar_estado_armazenamento()}"
            )

            arquivo = criar_chave_protegida(inicializacao_autorizada=True)

            print(
                f"Arquivo criado: "
                f"{arquivo.is_file()}"
            )

            print(
                f"Tamanho protegido: "
                f"{arquivo.stat().st_size} bytes"
            )

            print(
                f"Estado atual: "
                f"{consultar_estado_armazenamento()}"
            )

            conteudo = (
                obter_caminho_chave()
                .read_bytes()
            )

            print(
                f"Formato protegido: "
                f"{chave_esta_protegida(conteudo)}"
            )

            chave = carregar_chave_protegida()

            print(
                f"Tamanho da chave recuperada: "
                f"{len(chave)} bytes"
            )

            print(
                f"Criptografia funcional: "
                f"{validar_chave_protegida()}"
            )

            try:

                criar_chave_protegida(inicializacao_autorizada=True)

            except FileExistsError:

                print(
                    "Sobrescrita bloqueada: True"
                )

            else:

                raise RuntimeError(
                    "Sobrescrita indevida."
                )

            if not validar_chave_protegida():

                raise RuntimeError(
                    "Falha na validação."
                )

    print(
        "\nAmbiente temporário removido."
    )

    print(
        "Chave mestra verdadeira preservada."
    )

    print(
        "Teste concluído com sucesso."
    )


if __name__ == "__main__":

    main()


