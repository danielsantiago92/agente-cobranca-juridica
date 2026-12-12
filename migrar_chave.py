
import os
import hmac
import tempfile

from pathlib import Path
from getpass import getpass

from gerenciar_chaves import (
    obter_caminho_chave
)

from armazenamento_chave import (
    validar_chave,
    proteger_chave,
    recuperar_chave,
    chave_esta_protegida,
    validar_protecao
)

from recuperacao_chave import (
    recuperar_chave_protegida
)

from validar_recuperacao_nuvem import (
    validar_recuperacao_nuvem
)

from identidade_recuperacao import (
    ler_conteudo_recuperacao,
    validar_identidade_conteudo
)

from registro_instalacao import (
    garantir_registro_instalacao
)

import argparse

from controle_inicializacao import (
    controlar_inicializacao
)

def verificar_estado_chave():

    arquivo = obter_caminho_chave()

    if not arquivo.is_file():

        raise FileNotFoundError(
            "Chave mestra não encontrada."
        )

    conteudo = arquivo.read_bytes()

    if chave_esta_protegida(conteudo):

        recuperar_chave(conteudo)

        return "PROTEGIDA"

    validar_chave(conteudo)

    return "LEGADO"


def validar_copia_recuperacao(
    arquivo,
    senha,
    chave
):

    arquivo = Path(arquivo)

    if not arquivo.is_file():

        raise FileNotFoundError(
            "Cópia de recuperação não encontrada."
        )

    recuperada = recuperar_chave_protegida(
        arquivo.read_bytes(),
        senha
    )

    if recuperada != chave:

        raise RuntimeError(
            "A cópia não corresponde "
            "à chave mestra."
        )

    return True


def validar_recuperacao_migracao(
    arquivo,
    senha,
    chave_original,
    *,
    identidade_esperada
 ):

    validar_chave(chave_original)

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
            "Identidade SHA-256 da "
            "recuperação não corresponde "
            "ao registro."
        )

    chave_recuperada = (
        recuperar_chave_protegida(
            conteudo,
            senha
        )
    )

    validar_chave(
        chave_recuperada
    )

    if not hmac.compare_digest(
        chave_recuperada,
        chave_original
    ):

        raise RuntimeError(
            "A recuperação não corresponde "
            "à chave mestra original."
        )

    return True


def validar_chave_esperada(
    chave_atual,
    chave_esperada
):

    validar_chave(
        chave_atual
    )

    validar_chave(
        chave_esperada
    )

    if not hmac.compare_digest(
        chave_atual,
        chave_esperada
    ):

        raise RuntimeError(
            "A chave atual nao corresponde "
            "a chave esperada."
        )

    return True



def _migrar_chave(
    arquivo_recuperacao,
    senha,
    *,
    identidade_esperada,
    chave_esperada
):

    arquivo = obter_caminho_chave()

    estado = verificar_estado_chave()

    if estado == "PROTEGIDA":

        raise RuntimeError(
            "A chave já está protegida."
        )

    chave_original = arquivo.read_bytes()

    validar_chave_esperada(
        chave_original,
        chave_esperada
    )

    validar_recuperacao_migracao(
        arquivo_recuperacao,
        senha,
        chave_original,
        identidade_esperada=identidade_esperada
    )

    protegido = proteger_chave(
        chave_original
    )

    if not validar_protecao(
        chave_original,
        protegido
    ):

        raise RuntimeError(
            "Falha na proteção da chave."
        )

    temporario = None

    try:

        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=arquivo.parent,
            prefix="migracao_",
            suffix=".tmp",
            delete=False
        ) as destino:

            temporario = Path(
                destino.name
            )

            destino.write(
                protegido
            )

            destino.flush()

            os.fsync(
                destino.fileno()
            )

        conteudo_temporario = (
            temporario.read_bytes()
        )

        if not validar_protecao(
            chave_original,
            conteudo_temporario
        ):

            raise RuntimeError(
                "Arquivo temporário inválido."
            )

        garantir_registro_instalacao(
            registro_autorizado=True
        )

        validar_chave_esperada(
            arquivo.read_bytes(),
            chave_esperada
        )

        os.replace(
            temporario,
            arquivo
        )

        conteudo_final = arquivo.read_bytes()

        if not validar_protecao(
            chave_original,
            conteudo_final
        ):

            raise RuntimeError(
                "Falha na validação final. "
                "Utilize a recuperação externa."
            )

        return arquivo

    finally:

        if temporario is not None:

            temporario.unlink(
                missing_ok=True
            )

def migrar_chave(
    arquivo_recuperacao,
    senha,
    *,
    identidade_esperada,
    chave_esperada
):

    with controlar_inicializacao(
        inicializacao_autorizada=True
    ):

        return _migrar_chave(
            arquivo_recuperacao,
            senha,
            identidade_esperada=identidade_esperada,
            chave_esperada=chave_esperada
        )


def main(*, executar=False):

    print(
        "\n=== MIGRACAO SEGURA DA CHAVE ===\n"
    )

    estado = verificar_estado_chave()

    print(f"Estado atual: {estado}")

    if estado == "PROTEGIDA":

        print(
            "A chave já está protegida "
            "pela DPAPI."
        )

        return

    arquivo = obter_caminho_chave()

    chave_original = arquivo.read_bytes()

    validar_chave(
    chave_original
    )

    if executar:

        print("\nModo de migração definitiva.")

    else:

        print("\nModo de preparação.")

        print("Nenhum arquivo será modificado.")

    print(
        "\nUtilize uma recuperação confiável "
        "e sua identidade SHA-256 "
        "registrada anteriormente."
    )

    caminho = input(
        "Caminho da recuperação baixada: "
    ).strip().strip('"')

    identidade = input(
        "Identidade SHA-256 registrada: "
    ).strip()

    senha = getpass(
        "Senha de recuperação: "
    )

    validar_recuperacao_migracao(
        caminho,
        senha,
        chave_original,
        identidade_esperada=identidade
    )

    protegido = proteger_chave(
        chave_original
    )

    if not validar_protecao(
        chave_original,
        protegido
    ):

        raise RuntimeError(
            "Falha na proteção DPAPI."
        )

    print(
        "\n=== RESULTADO DA PREPARACAO ===\n"
    )

    print(
        "Identidade SHA-256 validada."
    )

    print(
        "Recuperação corresponde à chave original."
    )

    print(
        "Criptografia funcional: True"
    )

    print(
        "Proteção DPAPI válida: True"
    )

    print(
        f"Tamanho protegido previsto: "
        f"{len(protegido)} bytes"
    )

    print(
        "\nA migração definitiva substituirá "
        "o armazenamento da chave original."
    )

    confirmacao = input(
        "Digite MIGRAR para confirmar: "
    ).strip()

    if confirmacao != "MIGRAR":

        print("Operação cancelada.")

        return

    if arquivo.read_bytes() != chave_original:

        raise RuntimeError(
            "A chave original foi modificada."
        )
    
    validar_recuperacao_migracao(
        caminho,
        senha,
        chave_original,
        identidade_esperada=identidade
    )

    print(
        "\nRecuperação revalidada após confirmação."
    )

    print(
        "\nConfirmação humana recebida."
    )

    if executar:

        migrar_chave(
            caminho,
            senha,
            identidade_esperada=identidade,
            chave_esperada=chave_original
        )

        print("\nMigração concluída com sucesso.")

        print(
            f"Estado persistente: "
            f"{verificar_estado_chave()}"
        )

        return


    print(
        "Estado persistente: "
        f"{verificar_estado_chave()}"
    )

    print(
        "Chave original preservada."
    )

    print(
        "Migração definitiva ainda desativada."
    )

    print(
        "Preparação concluída com sucesso."
    )



if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Migração segura da chave mestra."
    )

    parser.add_argument(
        "--executar",
        action="store_true",
        help="Executar a migração definitiva."
    )

    argumentos = parser.parse_args()

    try:

        main(
            executar=argumentos.executar
        )

    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError
    ) as erro:

        print(
            f"Falha na operação: "
            f"{type(erro).__name__}"
        )

        raise SystemExit(1)

    

