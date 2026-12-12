
import os

from pathlib import Path

from gerenciar_chaves import (
    obter_pasta_seguranca,
    obter_caminho_chave
)


PASTA_PROJETO = Path(__file__).resolve().parent

EVIDENCIAS_OBRIGATORIAS = frozenset({

    "chave_mestra",

    "registro_instalacao",

    "banco_dados",

    "backups",

    "recuperacao_banco",

    "recuperacao_local",

    "recuperacao_externa"
})


def obter_caminho_registro():

    return (
        obter_pasta_seguranca().parent
        / "instalacao.reg"
    )


def caminho_existe(caminho):

    try:

        caminho.lstat()

        return True

    except FileNotFoundError:

        return False


def pasta_possui_arquivos(pasta):

    if not caminho_existe(pasta):

        return False

    if not pasta.is_dir():

        raise ValueError(
            "Caminho de pasta invalido."
        )

    return any(pasta.iterdir())


def investigar_instalacao():

    pasta_seguranca = obter_pasta_seguranca()

    pasta_onedrive = os.environ.get(
        "OneDrive"
    )

    evidencias = {

        "chave_mestra": caminho_existe(
            obter_caminho_chave()
        ),

        "registro_instalacao": (
            caminho_existe(
                obter_caminho_registro()
            )
            or caminho_existe(
                obter_caminho_registro().with_name(
                    "versao_criptografia.json"
                )
            )
        ),

        "banco_dados": caminho_existe(
            PASTA_PROJETO
            / "dados"
            / "escritorio.db"
        ),

        "backups": pasta_possui_arquivos(
            PASTA_PROJETO / "backups"
        ),

        "recuperacao_banco": pasta_possui_arquivos(
            PASTA_PROJETO / "recuperacao"
        ),

        "recuperacao_local": pasta_possui_arquivos(
            pasta_seguranca / "recuperacao"
        ),

        "recuperacao_externa": None
    }

    if pasta_onedrive:

        pasta_externa = Path(pasta_onedrive)

        if pasta_externa.is_dir():

            evidencias["recuperacao_externa"] = (
                pasta_possui_arquivos(
                    pasta_externa
                    / "AgenteCobranca_Seguranca"
                )
            )

    return evidencias



def classificar_instalacao(evidencias):

    if not isinstance(evidencias, dict):

        return "INDETERMINADA"

    if any(

        evidencias.get(campo) is True

        for campo in EVIDENCIAS_OBRIGATORIAS

    ):

        return "INSTALACAO_EXISTENTE"

    if set(evidencias) != EVIDENCIAS_OBRIGATORIAS:

        return "INDETERMINADA"

    if any(

        valor is not False

        for valor in evidencias.values()

    ):

        return "INDETERMINADA"

    return "SEM_EVIDENCIAS"



def consultar_estado_instalacao():

    evidencias = investigar_instalacao()

    return classificar_instalacao(
        evidencias
    )


def main():

    print(
        "\n=== DIAGNOSTICO DA INSTALACAO ===\n"
    )

    evidencias = investigar_instalacao()

    for nome, valor in evidencias.items():

        if valor is True:

            resultado = "DETECTADO"

        elif valor is False:

            resultado = "NAO DETECTADO"

        else:

            resultado = "NAO VERIFICADO"

        print(f"{nome}: {resultado}")

    estado = classificar_instalacao(
        evidencias
    )

    print(f"\nEstado: {estado}")

    if estado == "INSTALACAO_EXISTENTE":

        print(
            "Inicializacao de nova chave nao recomendada."
        )

    elif estado == "INDETERMINADA":

        print(
            "Nao foi possivel concluir o diagnostico."
        )

    else:

        print(
            "Nenhuma evidencia conhecida encontrada."
        )

        print(
            "Confirmacao humana ainda necessaria."
        )

    print(
        "\nNenhum arquivo foi modificado."
    )


if __name__ == "__main__":

    try:

        main()

    except (ValueError, RuntimeError, OSError) as erro:

        print(
            f"Falha no diagnostico: {type(erro).__name__}"
        )

        raise SystemExit(1)

