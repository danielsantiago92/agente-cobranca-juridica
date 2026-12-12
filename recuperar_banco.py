
import os
import argparse
import sqlite3

from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory

from banco_dados import CAMINHO_BANCO

from restaurar_backup import (
    abrir_backup_protegido,
    validar_banco
)

from persistencia_protegida import (
    exigir_banco_protegido
)

from controle_inicializacao import (
    controlar_inicializacao
)

from aplicar_migracao import (
    calcular_hash,
    verificar_arquivos_auxiliares
)

from dados_protegidos import recuperar_registro
from gerenciar_chaves import carregar_chave_mestra


def validar_conteudo(conexao):

    validar_banco(conexao)
    exigir_banco_protegido(conexao)

    chave = carregar_chave_mestra()

    consultas = (
        "SELECT nome, telefone, email FROM clientes",
        "SELECT mensagem FROM cobrancas"
    )

    for consulta in consultas:

        for registro in conexao.execute(consulta):

            recuperar_registro(
                dict(registro),
                chave=chave
            )


def recuperar_banco(
    arquivo,
    *,
    recuperacao_autorizada=False
):

    if recuperacao_autorizada is not True:
        raise PermissionError(
            "Recuperacao nao autorizada."
        )

    principal = CAMINHO_BANCO.resolve()
    arquivo = Path(arquivo).resolve()

    if os.path.lexists(principal):
        raise FileExistsError(
            "Banco principal existente. "
            "Substituicao bloqueada."
        )

    verificar_arquivos_auxiliares(principal)

    hash_backup = calcular_hash(arquivo)

    with abrir_backup_protegido(arquivo) as conexao:

        validar_conteudo(conexao)
        dados = conexao.serialize()

    with controlar_inicializacao(
        inicializacao_autorizada=True
    ):

        if os.path.lexists(principal):
            raise FileExistsError(
                "Banco principal existente."
            )

        verificar_arquivos_auxiliares(principal)

        principal.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with TemporaryDirectory(
            dir=principal.parent
        ) as pasta:

            candidato = Path(pasta) / "recuperado.db"

            with candidato.open("xb") as destino:

                destino.write(dados)
                destino.flush()
                os.fsync(destino.fileno())

            with closing(
                sqlite3.connect(
                    candidato.as_uri() + "?mode=ro",
                    uri=True
                )
            ) as conexao:

                conexao.row_factory = sqlite3.Row

                validar_conteudo(conexao)

            hash_candidato = calcular_hash(candidato)

            if candidato.read_bytes() != dados:
                raise RuntimeError(
                    "Candidato divergente."
                )

            if calcular_hash(arquivo) != hash_backup:
                raise RuntimeError(
                    "Backup original alterado."
                )

            verificar_arquivos_auxiliares(principal)

            if os.path.lexists(principal):
                raise FileExistsError(
                    "Banco principal existente."
                )

            # Publicacao sem sobrescrever arquivo existente.
            os.link(candidato, principal)

            if calcular_hash(principal) != hash_candidato:
                raise RuntimeError(
                    "Falha na verificacao final."
                )

            with closing(
                sqlite3.connect(
                    principal.as_uri() + "?mode=ro",
                    uri=True
                )
            ) as conexao:

                conexao.row_factory = sqlite3.Row

                validar_conteudo(conexao)

    return {
        "modo": "RECUPERACAO_CONCLUIDA",
        "integridade": True,
        "versao_criptografia": 1
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--backup",
        type=Path,
        required=True
    )

    parser.add_argument(
        "--executar",
        action="store_true"
    )

    args = parser.parse_args()

    with abrir_backup_protegido(args.backup) as conexao:

        validar_conteudo(conexao)

    print("Backup validado: OK")
    print("Campos protegidos: OK")

    if not args.executar:

        print("Modo: SIMULACAO")
        print("Nenhum banco foi alterado.")
        return

    if os.path.lexists(CAMINHO_BANCO):

        print("Recuperacao bloqueada.")
        print("O banco principal ainda existe.")
        return

    print("ATENCAO: RECUPERACAO DEFINITIVA")

    confirmacao = input(
        "Digite RECUPERAR para confirmar: "
    ).strip()

    if confirmacao != "RECUPERAR":

        print("Operacao cancelada.")
        return

    resultado = recuperar_banco(
        args.backup,
        recuperacao_autorizada=True
    )

    print(resultado["modo"])


if __name__ == "__main__":
    main()

