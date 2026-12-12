
from pathlib import Path
from getpass import getpass

from gerenciar_chaves import (
    carregar_chave_mestra
)

from exportar_chave import (
    obter_caminho_recuperacao
)

from recuperacao_externa import (
    obter_caminho_externo,
    comparar_arquivos
)

from recuperacao_chave import (
    recuperar_chave_protegida
)

from criptografia import (
    criptografar_texto,
    descriptografar_texto
)

from armazenamento_chave import validar_chave

def validar_recuperacao_nuvem(
    arquivo,
    senha,
    *,
    chave_esperada=None
):

    arquivo = Path(arquivo).resolve()

    if not arquivo.is_file():

        raise FileNotFoundError(
            "Arquivo baixado não encontrado."
        )

    if arquivo.suffix.lower() != ".rec":

        raise ValueError(
            "Extensão de arquivo inválida."
        )

    origem = obter_caminho_recuperacao()

    externo = obter_caminho_externo()

    for caminho in (origem, externo):

        if arquivo == caminho.resolve():

            raise ValueError(
                "Utilize uma cópia baixada "
                "pelo navegador."
            )

        if caminho.exists():

            if arquivo.samefile(caminho):

                raise ValueError(
                    "Utilize um arquivo independente."
                )

    if arquivo.stat().st_size != 160:

        raise ValueError(
            "Tamanho de arquivo inválido."
        )

    conteudo = arquivo.read_bytes()

    chave_recuperada = (
        recuperar_chave_protegida(
            conteudo,
            senha
        )
    )

    if chave_esperada is None:

     chave_original = carregar_chave_mestra()

    else:

     validar_chave(chave_esperada)

     chave_original = chave_esperada

    integridade = comparar_arquivos(
        origem,
        arquivo
    )

    chave_identica = (
        chave_recuperada == chave_original
    )

    texto = "Validacao de recuperacao"

    criptografado = criptografar_texto(
        texto,
        chave_original
    )

    recuperado = descriptografar_texto(
        criptografado,
        chave_recuperada
    )

    return {
        "tamanho_bytes":
            len(conteudo),

        "integridade_sha256":
            integridade,

        "chave_identica":
            chave_identica,

        "criptografia_funcional":
            recuperado == texto
    }


def main():

    print(
        "\n=== VALIDACAO DA RECUPERACAO "
        "PELA NUVEM ===\n"
    )

    arquivo = input(
        "Caminho do arquivo baixado: "
    ).strip().strip('"')

    senha = getpass(
        "Senha de recuperação: "
    )

    resultado = validar_recuperacao_nuvem(
        arquivo,
        senha
    )

    print(
        f"\nTamanho: "
        f"{resultado['tamanho_bytes']} bytes"
    )

    print(
        f"Integridade SHA-256: "
        f"{resultado['integridade_sha256']}"
    )

    print(
        f"Chave original recuperada: "
        f"{resultado['chave_identica']}"
    )

    print(
        f"Criptografia funcional: "
        f"{resultado['criptografia_funcional']}"
    )

    sucesso = all([
        resultado["integridade_sha256"],
        resultado["chave_identica"],
        resultado["criptografia_funcional"]
    ])

    if not sucesso:

        raise RuntimeError(
            "Falha na validação."
        )

    print(
        "\nNenhum arquivo original modificado."
    )

    print(
        "Recuperação pela nuvem validada."
    )

    print(
        "Teste concluído com sucesso."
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
            f"Falha na validação: "
            f"{type(erro).__name__}"
        )

        raise SystemExit(1)

