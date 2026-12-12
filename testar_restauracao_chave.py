
import os

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from criptografia import (
    gerar_chave,
    criptografar_texto,
    descriptografar_texto
)

from armazenamento_chave import (
    proteger_chave,
    chave_esta_protegida
)

from gerenciar_chaves import (
    obter_caminho_chave,
    carregar_chave_protegida,
    consultar_estado_armazenamento
)

from recuperacao_chave import (
    proteger_chave_recuperacao
)

from identidade_recuperacao import (
    calcular_identidade
)

from restaurar_chave import (
    restaurar_chave
)

def main():

    print(
        "\n=== TESTE DE RESTAURACAO DA CHAVE ===\n"
    )

    with TemporaryDirectory() as pasta:

        raiz = Path(pasta)

        with patch.dict(
            os.environ,
            {
                "LOCALAPPDATA": str(raiz)
            }
        ):

            chave_original = gerar_chave()

            senha = "SenhaFicticiaRestauracao2026!"

            texto_original = (
                "Informacao confidencial ficticia"
            )

            criptografado = criptografar_texto(
                texto_original,
                chave_original
            )

            destino = obter_caminho_chave()

            destino.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            destino.write_bytes(
                proteger_chave(chave_original)
            )

            print(
                "Chave inicial protegida:",
                chave_esta_protegida(
                    destino.read_bytes()
                )
            )

            recuperacao = (
                raiz / "chave_recuperacao.rec"
            )

            conteudo_original = (
                proteger_chave_recuperacao(
                    chave_original,
                    senha
                )
            )

            recuperacao.write_bytes(
                conteudo_original
            )

            identidade = calcular_identidade(
                recuperacao
            )

            print(
                "Identidade registrada:",
                len(identidade) == 64
            )

            destino.unlink()

            print(
                "Perda simulada da chave:",
                not destino.exists()
            )

            restaurado = restaurar_chave(
                recuperacao,
                senha,
                identidade_esperada=identidade
            )

            chave_restaurada = (
                carregar_chave_protegida()
            )

            texto_recuperado = descriptografar_texto(
                criptografado,
                chave_restaurada
            )

            resultados = {

                "Arquivo restaurado":
                    restaurado.is_file(),

                "Protecao DPAPI":
                    chave_esta_protegida(
                        restaurado.read_bytes()
                    ),

                "Estado correto":
                    consultar_estado_armazenamento()
                    == "DPAPI",

                "Chave original recuperada":
                    chave_restaurada == chave_original,

                "Dados antigos recuperados":
                    texto_recuperado == texto_original,

                "Copia de recuperacao preservada":
                    recuperacao.read_bytes()
                    == conteudo_original,

                "Identidade preservada":
                    calcular_identidade(recuperacao)
                    == identidade

            }

            print(
                "\n=== RESULTADOS ===\n"
            )

            for descricao, resultado in resultados.items():

                print(
                    f"{descricao}: {resultado}"
                )

            if not all(resultados.values()):

                raise RuntimeError(
                    "Falha na demonstracao."
                )

            print(
                "\nRestauracao validada com sucesso."
            )

    print(
        "Arquivos temporarios removidos."
    )

if __name__ == "__main__":

    main()

    