import os

from getpass import getpass

from gerenciar_chaves import (
    obter_caminho_chave,
    carregar_chave_protegida,
    consultar_estado_armazenamento
)

from recuperacao_chave import (
    recuperar_chave_protegida
)

from armazenamento_chave import (
    proteger_chave,
    validar_protecao,
    validar_chave
)

from identidade_recuperacao import (
    ler_conteudo_recuperacao,
    validar_identidade_conteudo
)

from registro_instalacao import (
    garantir_registro_instalacao
)

def carregar_recuperacao_validada(
    arquivo,
    senha,
    identidade_esperada
):

    conteudo = ler_conteudo_recuperacao(
        arquivo
    )

    identidade_valida = (
        validar_identidade_conteudo(
            conteudo,
            identidade_esperada
        )
    )

    if not identidade_valida:

        raise ValueError(
            "Identidade da recuperação "
            "não corresponde ao registro."
        )

    chave = recuperar_chave_protegida(
        conteudo,
        senha
    )

    validar_chave(chave)

    return chave


def restaurar_chave(
    arquivo_recuperacao,
    senha,
    *,
    identidade_esperada
):

    destino = obter_caminho_chave()

    if destino.exists():

        raise FileExistsError(
            "Já existe uma chave mestra. "
            "Restauração bloqueada."
        )

    chave = carregar_recuperacao_validada(
        arquivo_recuperacao,
        senha,
        identidade_esperada
    )

    protegido = proteger_chave(
        chave
    )

    if not validar_protecao(
        chave,
        protegido
    ):

        raise RuntimeError(
            "Falha na proteção da chave."
        )

    garantir_registro_instalacao(
        registro_autorizado=True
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
                protegido
            )

            arquivo.flush()

            os.fsync(
                arquivo.fileno()
            )

        recuperada = carregar_chave_protegida()

        if recuperada != chave:

            raise RuntimeError(
                "A chave restaurada não "
                "corresponde à original."
            )

        if not validar_protecao(
            chave,
            destino.read_bytes()
        ):

            raise RuntimeError(
                "Falha na validação final."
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
        "\n=== RESTAURACAO DA CHAVE MESTRA ===\n"
    )

    destino = obter_caminho_chave()

    if destino.exists():

        print(
            "Já existe uma chave mestra."
        )

        print(
            "Restauração bloqueada."
        )

        return

    print(
        "Nenhuma chave mestra encontrada."
    )

    print(
        "\nUtilize somente uma cópia "
        "de recuperação confiável."
    )

    caminho = input(
        "Caminho da recuperação: "
    ).strip().strip('"')

    identidade = input(
        "Identidade SHA-256 registrada: "
    ).strip()

    senha = getpass(
        "Senha de recuperação: "
    )

    carregar_recuperacao_validada(
        caminho,
        senha,
        identidade
    )

    print(
        "\nIdentidade SHA-256 validada."
    )

    print(
        "Cópia de recuperação validada."
    )

    print(
        "A chave será protegida pela DPAPI."
    )

    confirmacao = input(
        "Digite RESTAURAR para confirmar: "
    ).strip()

    if confirmacao != "RESTAURAR":

        print(
            "Operação cancelada."
        )

        return

    arquivo = restaurar_chave(
        caminho,
        senha,
        identidade_esperada=identidade
    )

    estado = consultar_estado_armazenamento()

    if estado != "DPAPI":

        raise RuntimeError(
            "Estado de armazenamento inválido."
        )

    print(
        "\n=== RESULTADO DA RESTAURACAO ===\n"
    )

    print(
        f"Arquivo restaurado: "
        f"{arquivo.is_file()}"
    )

    print(
        f"Estado: {estado}"
    )

    print(
        "Restauração concluída com sucesso."
    )


if __name__ == "__main__":

    try:

        main()

    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError
    ) as erro:

        print(
            f"Falha na restauração: "
            f"{type(erro).__name__}"
        )

        raise SystemExit(1)
