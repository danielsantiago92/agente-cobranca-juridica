import os
import sqlite3
import argparse

import shutil
import hashlib

from controle_inicializacao import controlar_inicializacao

from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from pathlib import Path
from contextlib import closing

from banco_dados import CAMINHO_BANCO

from gerenciar_chaves import (
    carregar_chave_mestra
)

from restaurar_backup import validar_banco

from migrar_banco import (
    validar_campos,
    validar_registros_completos,
    validar_estrutura_completa
)

from persistencia_protegida import (
    consultar_versao_criptografia
)

from registro_instalacao import (
    exigir_criptografia_permanente
)


def obter_pasta_migracao():

    return (
        Path(os.environ["LOCALAPPDATA"])
        / "AgenteCobrancaJuridica"
        / "seguranca"
        / "migracao"
    )


def verificar_arquivos_auxiliares(caminho):

    for sufixo in ("-wal", "-shm", "-journal"):

        arquivo = Path(str(caminho) + sufixo)

        if arquivo.exists():

            raise RuntimeError(
                "Banco possui arquivos auxiliares. "
                "Revisao necessaria."
            )


def selecionar_candidato():

    pasta = obter_pasta_migracao()

    arquivos = sorted(
        pasta.glob("escritorio_criptografado_*.db"),
        reverse=True
    )

    if not arquivos:

        raise FileNotFoundError(
            "Banco candidato nao encontrado."
        )

    return arquivos[0]


def abrir_somente_leitura(caminho):

    conexao = sqlite3.connect(
        caminho.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    conexao.row_factory = sqlite3.Row

    return conexao


def validar_substituicao(candidato):

    candidato = Path(candidato).resolve()

    principal = CAMINHO_BANCO.resolve()

    if not principal.is_file():

        raise FileNotFoundError(
            "Banco principal nao encontrado."
        )

    if not candidato.is_file():

        raise FileNotFoundError(
            "Candidato nao encontrado."
        )

    if candidato.parent != obter_pasta_migracao().resolve():

        raise ValueError(
            "Candidato fora da pasta autorizada."
        )

    if candidato.samefile(principal):

        raise ValueError(
            "Candidato corresponde ao banco principal."
        )

    verificar_arquivos_auxiliares(principal)
    verificar_arquivos_auxiliares(candidato)

    chave = carregar_chave_mestra()

    with closing(
        abrir_somente_leitura(principal)
    ) as origem:

        origem.execute("BEGIN")

        validar_banco(origem)

        if consultar_versao_criptografia(origem) != 0:

            raise RuntimeError(
                "Banco principal nao esta em modo legado."
            )

        with closing(
            abrir_somente_leitura(candidato)
        ) as destino:

            destino.execute("BEGIN")

            validar_banco(destino)

            validar_campos(
                origem,
                destino,
                chave
            )

            tabelas = validar_registros_completos(
                origem,
                destino,
                chave
            )

            objetos = validar_estrutura_completa(
                origem,
                destino
            )

    return {
        "principal": principal,
        "candidato": candidato,
        "tabelas": tabelas,
        "objetos": objetos,
        "integridade": True,
        "modo": "SIMULACAO"
    }


def criar_backup_migracao():

    principal = CAMINHO_BANCO.resolve()

    verificar_arquivos_auxiliares(principal)

    pasta = obter_pasta_migracao() / "backup_legado"

    pasta.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    destino = pasta / f"escritorio_legado_{timestamp}.db"

    with TemporaryDirectory(dir=pasta) as temporario:

        caminho = Path(temporario) / "backup.db"

        with closing(
            abrir_somente_leitura(principal)
        ) as origem:

            origem.execute("BEGIN")

            validar_banco(origem)

            with closing(
                sqlite3.connect(caminho)
            ) as copia:

                origem.backup(copia)

                validar_banco(copia)

                if list(origem.iterdump()) != list(copia.iterdump()):

                    raise RuntimeError(
                        "Backup divergente do banco original."
                    )

        with caminho.open("r+b") as arquivo:

            os.fsync(arquivo.fileno())

        caminho.rename(destino)

    return destino

def calcular_hash(arquivo):

    return hashlib.sha256(
        Path(arquivo).read_bytes()
    ).hexdigest()


def substituir_arquivo_validado(
    principal,
    candidato,
    *,
    hash_original_esperado=None,
    hash_candidato_esperado=None
):

    principal = Path(principal).resolve()
    candidato = Path(candidato).resolve()

    if not principal.is_file():
        raise FileNotFoundError(
            "Banco principal inexistente."
        )

    if not candidato.is_file():
        raise FileNotFoundError(
            "Candidato inexistente."
        )

    if principal.samefile(candidato):
        raise ValueError(
            "Origem e destino identicos."
        )

    verificar_arquivos_auxiliares(principal)
    verificar_arquivos_auxiliares(candidato)

    hash_original = calcular_hash(principal)
    hash_candidato = calcular_hash(candidato)


    if (
        hash_original_esperado is not None
        and hash_original != hash_original_esperado
    ):
        raise RuntimeError("Banco principal alterado apos validacao.")

    if (
        hash_candidato_esperado is not None
        and hash_candidato != hash_candidato_esperado
    ):
        raise RuntimeError("Candidato alterado apos validacao.")

    
    with TemporaryDirectory(
        dir=principal.parent
    ) as pasta:

        temporario = Path(pasta) / "substituto.db"

        shutil.copyfile(
            candidato,
            temporario
        )

        if calcular_hash(temporario) != hash_candidato:

            raise RuntimeError(
                "Copia do candidato divergente."
            )

        with closing(
            abrir_somente_leitura(temporario)
        ) as conexao:

            validar_banco(conexao)

            if consultar_versao_criptografia(conexao) != 1:

                raise RuntimeError(
                    "Candidato sem criptografia."
                )

        with temporario.open("r+b") as arquivo:

            os.fsync(arquivo.fileno())

        verificar_arquivos_auxiliares(principal)

        if calcular_hash(principal) != hash_original:

            raise RuntimeError(
                "Banco principal alterado."
            )

        os.replace(
            temporario,
            principal
        )

        if calcular_hash(principal) != hash_candidato:

            raise RuntimeError(
                "Falha na verificacao final."
            )

    return True

def executar_migracao(
    candidato,
    *,
    migracao_autorizada=False
):

    if migracao_autorizada is not True:

        raise PermissionError(
            "Migracao nao autorizada."
        )

    from proteger_backup import (
    proteger_backup,
    recuperar_backup_protegido
    )

    with controlar_inicializacao(
        inicializacao_autorizada=True
    ):

        resultado = validar_substituicao(
            candidato
        )

        principal = resultado["principal"]
        candidato = resultado["candidato"]

        hash_original = calcular_hash(principal)
        hash_candidato = calcular_hash(candidato)

        backup = criar_backup_migracao()

        backup_protegido = proteger_backup(
            backup
        )

        dados_recuperados = recuperar_backup_protegido(
            backup_protegido
        )

        if dados_recuperados != backup.read_bytes():

            raise RuntimeError(
                "Backup de emergencia divergente."
            )

        with closing(
            sqlite3.connect(":memory:")
        ) as recuperado:

            recuperado.deserialize(dados_recuperados)

            recuperado.row_factory = sqlite3.Row

            validar_banco(recuperado)

            with closing(
                abrir_somente_leitura(candidato)
            ) as destino:

                chave = carregar_chave_mestra()

                validar_campos(
                    recuperado,
                    destino,
                    chave
                )

                validar_registros_completos(
                    recuperado,
                    destino,
                    chave
                )

                validar_estrutura_completa(
                    recuperado,
                    destino
                )

        validar_substituicao(candidato)

        if calcular_hash(principal) != hash_original:

            raise RuntimeError(
                "Banco principal alterado."
            )

        if calcular_hash(candidato) != hash_candidato:

            raise RuntimeError(
                "Candidato alterado."
            )

        exigir_criptografia_permanente(
          operacao_autorizada=True
        )

        substituir_arquivo_validado(
            principal,
            candidato,
            hash_original_esperado=hash_original,
            hash_candidato_esperado=hash_candidato
        )

        with closing(
            abrir_somente_leitura(principal)
        ) as conexao:

            validar_banco(conexao)

            if consultar_versao_criptografia(conexao) != 1:

                raise RuntimeError(
                    "Criptografia nao confirmada."
                )

        if calcular_hash(principal) != hash_candidato:

            raise RuntimeError(
                "Banco final divergente."
            )

        return {
            "modo": "MIGRACAO_CONCLUIDA",
            "backup": backup,
            "backup_protegido": backup_protegido,
            "integridade": True,
            "versao_criptografia": 1
        }
    

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--candidato",
        type=Path,
        default=None
    )

    parser.add_argument(
        "--executar",
        action="store_true",
        help="Executa a migracao definitiva."
    )

    args = parser.parse_args()

    print("=" * 60)
    print("PREPARACAO DA SUBSTITUICAO CRIPTOGRAFICA")
    print("=" * 60)

    try:

        candidato = (
            args.candidato
            if args.candidato is not None
            else selecionar_candidato()
        )

        if args.executar:

            validar_substituicao(candidato)

            print("\nATENCAO: MIGRACAO DEFINITIVA")
            print("Candidato:", candidato.name)
            print("O banco principal sera substituido.")
            print("Um backup protegido sera criado.")

            confirmacao = input(
                "\nDigite MIGRAR para confirmar: "
            ).strip()

            if confirmacao != "MIGRAR":

                print("Migracao cancelada.")

                return

            resultado = executar_migracao(
                candidato,
                migracao_autorizada=True
            )

            print("\nMigracao concluida com sucesso.")
            print("Modo:", resultado["modo"])
            print("Backup:", resultado["backup"])
            print(
                "Backup protegido:",
                resultado["backup_protegido"]
            )
            print(
                "Versao da criptografia:",
                resultado["versao_criptografia"]
            )

            return

        resultado = validar_substituicao(
            candidato
        )

        print(
            "Candidato:",
            resultado["candidato"].name
        )

        print(
            "Tabelas validadas:",
            resultado["tabelas"]
        )

        print(
            "Objetos SQL validados:",
            resultado["objetos"]
        )

        print("Integridade: OK")
        print("Equivalencia dos registros: OK")
        print("Modo: SIMULACAO")

        print("\nBanco candidato aprovado na validacao.")
        print("Banco principal preservado.")

    except Exception as erro:

        print(
            "Operacao interrompida:",
            type(erro).__name__
        )

        raise SystemExit(1)


if __name__ == "__main__":

    main()

    