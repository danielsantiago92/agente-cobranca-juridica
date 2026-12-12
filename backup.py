
import sqlite3
import logging

from pathlib import Path

from datetime import datetime, timedelta, timezone

from banco_dados import CAMINHO_BANCO

from contextlib import closing

PASTA_BACKUPS = (
    Path(__file__).resolve().parent / "backups"
)

DIAS_RETENCAO = 30


def verificar_integridade(conexao):

    resultado = conexao.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    return (
        len(resultado) == 1
        and resultado[0][0] == "ok"
    )


def criar_backup():

    from proteger_backup import proteger_dados_backup

    from persistencia_protegida import exigir_banco_protegido

    from controle_inicializacao import (
        bloqueio_inicializacao_existe
    )

    if bloqueio_inicializacao_existe():

        raise PermissionError(
            "Backup bloqueado pela seguranca."
        )

    if not CAMINHO_BANCO.is_file():

        raise FileNotFoundError(
            "Banco de dados nao encontrado."
        )

    PASTA_BACKUPS.mkdir(
        parents=True,
        exist_ok=True
    )

    agora = datetime.now(timezone.utc)

    nome = agora.strftime(
        "escritorio_%Y%m%d_%H%M%S_%f.enc"
    )

    destino = PASTA_BACKUPS / nome

    with closing(
        sqlite3.connect(
            CAMINHO_BANCO.as_uri() + "?mode=ro",
            uri=True
        )
    ) as origem:

        origem.execute("BEGIN")

        exigir_banco_protegido(origem)

        with closing(
            sqlite3.connect(":memory:")
        ) as copia:

            origem.backup(copia)

            if not verificar_integridade(copia):

                raise RuntimeError(
                    "Backup com falha de integridade."
                )

            exigir_banco_protegido(copia)

            dados = copia.serialize()

    if bloqueio_inicializacao_existe():

        raise PermissionError(
            "Backup bloqueado pela seguranca."
        )

    arquivo = proteger_dados_backup(
        dados,
        destino
    )

    logging.info(
        "Backup protegido e validado: %s",
        arquivo.name
    )

    return arquivo



def limpar_backups_antigos():

    from restaurar_backup import recuperar_em_memoria

    limite = (
        datetime.now(timezone.utc)
        - timedelta(days=DIAS_RETENCAO)
    )

    arquivos = sorted(
        PASTA_BACKUPS.glob("escritorio_*.enc"),
        key=lambda arquivo: arquivo.stat().st_mtime,
        reverse=True
    )

    validos = []

    for arquivo in arquivos:

        try:

            recuperar_em_memoria(arquivo)

            validos.append(arquivo)

        except Exception:

            logging.warning(
                "Backup invalido preservado para revisao: %s",
                arquivo.name
            )

    removidos = 0

    # Preserva pelo menos um backup recuperavel.

    for arquivo in validos[1:]:

        modificacao = datetime.fromtimestamp(
            arquivo.stat().st_mtime,
            tz=timezone.utc
        )

        if modificacao < limite:

            arquivo.unlink()

            removidos += 1

            logging.info(
                "Backup antigo removido: %s",
                arquivo.name
            )

    return removidos


def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    try:

        arquivo = criar_backup()

        removidos = limpar_backups_antigos()

        tamanho = arquivo.stat().st_size / 1024

        print("\n=== BACKUP DO BANCO ===")

        print(f"Arquivo: {arquivo.name}")

        print(f"Tamanho: {tamanho:.2f} KB")

        print("Integridade: OK")

        print(f"Backups removidos: {removidos}")

        print("Backup concluído com sucesso!")

    except Exception:

        logging.exception(
            "Falha ao executar o backup."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    main()

