import sqlite3
import os
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime
from contextlib import closing
from collections import Counter
from banco_dados import CAMINHO_BANCO
from gerenciar_chaves import carregar_chave_mestra

from dados_protegidos import (
    proteger_registro,
    recuperar_registro
)

from persistencia_protegida import (
    consultar_versao_criptografia
)

from restaurar_backup import validar_banco

from financeiro import (
    analisar_financeiro,
    gerar_resumo
)


def migrar_campos(conexao, chave):

    if consultar_versao_criptografia(conexao) != 0:

        raise RuntimeError(
            "Banco ja criptografado."
        )

    clientes = conexao.execute("""
        SELECT id_cliente, nome, telefone, email
        FROM clientes
    """).fetchall()

    for cliente in clientes:

        protegido = proteger_registro(
            cliente,
            chave=chave
        )

        conexao.execute("""
            UPDATE clientes
            SET nome = ?,
                telefone = ?,
                email = ?
            WHERE id_cliente = ?
        """, (
            protegido["nome"],
            protegido["telefone"],
            protegido["email"],
            protegido["id_cliente"]
        ))

    cobrancas = conexao.execute("""
        SELECT id_cobranca, mensagem
        FROM cobrancas
    """).fetchall()

    for cobranca in cobrancas:

        protegido = proteger_registro(
            cobranca,
            chave=chave
        )

        conexao.execute("""
            UPDATE cobrancas
            SET mensagem = ?
            WHERE id_cobranca = ?
        """, (
            protegido["mensagem"],
            protegido["id_cobranca"]
        ))

    conexao.execute("""
        CREATE TABLE seguranca_dados (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            versao INTEGER NOT NULL CHECK (versao = 1)
        )
    """)

    conexao.execute("""
        INSERT INTO seguranca_dados
        VALUES (1, 1)
    """)

    return {
        "clientes": len(clientes),
        "cobrancas": len(cobrancas)
    }


def validar_campos(origem, destino, chave):

    consultas = (
        """
        SELECT id_cliente, nome, telefone, email
        FROM clientes
        ORDER BY id_cliente
        """,
        """
        SELECT id_cobranca, mensagem
        FROM cobrancas
        ORDER BY id_cobranca
        """
    )

    for consulta in consultas:

        originais = origem.execute(
            consulta
        ).fetchall()

        protegidos = destino.execute(
            consulta
        ).fetchall()

        if len(originais) != len(protegidos):

            raise RuntimeError(
                "Quantidade de registros divergente."
            )

        for original, protegido in zip(
            originais,
            protegidos
        ):

            recuperado = recuperar_registro(
                protegido,
                chave=chave
            )

            if dict(original) != recuperado:

                raise RuntimeError(
                    "Dados recuperados divergentes."
                )

    return True


def validar_registros_completos(origem, destino, chave):

    tabelas = origem.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name
    """).fetchall()

    for tabela in tabelas:

        nome = tabela[0]

        identificador = '"' + nome.replace('"', '""') + '"'

        consulta = f"SELECT * FROM {identificador}"

        originais = origem.execute(
            consulta
        ).fetchall()

        migrados = destino.execute(
            consulta
        ).fetchall()

        registros_originais = Counter(
            tuple(registro)
            for registro in originais
        )

        if nome in ("clientes", "cobrancas"):

            registros_migrados = Counter(
                tuple(
                    recuperar_registro(
                        registro,
                        chave=chave
                    ).values()
                )
                for registro in migrados
            )

        else:

            registros_migrados = Counter(
                tuple(registro)
                for registro in migrados
            )

        if registros_originais != registros_migrados:

            raise RuntimeError(
                f"Divergencia na tabela: {nome}"
            )

    return len(tabelas)

def validar_estrutura_completa(origem, destino):

    consulta = """
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE name != 'seguranca_dados'
        ORDER BY type, name
    """

    estrutura_original = [
        tuple(registro)
        for registro in origem.execute(consulta)
    ]

    estrutura_migrada = [
        tuple(registro)
        for registro in destino.execute(consulta)
    ]

    if estrutura_original != estrutura_migrada:

        raise RuntimeError(
            "Divergencia na estrutura do banco."
        )

    if consultar_versao_criptografia(destino) != 1:

        raise RuntimeError(
            "Versao de criptografia invalida."
        )

    return len(estrutura_original)

def gerar_banco_candidato(origem, destino, chave):

    pasta = (
        Path(os.environ["LOCALAPPDATA"])
        / "AgenteCobrancaJuridica"
        / "seguranca"
        / "migracao"
    )

    pasta.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    caminho_final = (
        pasta / f"escritorio_criptografado_{timestamp}.db"
    )

    with TemporaryDirectory(dir=pasta) as temporario:

        caminho_temporario = (
            Path(temporario) / "candidato.db"
        )

        destino.execute(
            "VACUUM INTO ?",
            (str(caminho_temporario),)
        )

        uri = (
            caminho_temporario.resolve().as_uri()
            + "?mode=ro"
        )

        with closing(
            sqlite3.connect(uri, uri=True)
        ) as candidato:

            candidato.row_factory = sqlite3.Row

            validar_banco(candidato)

            validar_campos(
                origem,
                candidato,
                chave
            )

            validar_registros_completos(
                origem,
                candidato,
                chave
            )

            validar_estrutura_completa(
                origem,
                candidato
            )

            financeiro_original = gerar_resumo(
                analisar_financeiro(origem)
            )

            financeiro_candidato = gerar_resumo(
                analisar_financeiro(candidato)
            )

            if financeiro_original != financeiro_candidato:

                raise RuntimeError(
                    "Divergencia financeira no arquivo."
                )

        with caminho_temporario.open("r+b") as arquivo:

            os.fsync(arquivo.fileno())

        caminho_temporario.rename(caminho_final)

    return caminho_final


def simular_migracao(*, gerar_arquivo=False):

    chave = carregar_chave_mestra()

    uri = (
        CAMINHO_BANCO.resolve().as_uri()
        + "?mode=ro"
    )

    with closing(
        sqlite3.connect(uri, uri=True)
    ) as origem:

        origem.row_factory = sqlite3.Row

        origem.execute("BEGIN")

        validar_banco(origem)

        if consultar_versao_criptografia(origem) != 0:

            raise RuntimeError(
                "Banco de origem ja criptografado."
            )

        financeiro_original = gerar_resumo(
            analisar_financeiro(origem)
        )

        with closing(
            sqlite3.connect(":memory:")
        ) as destino:

            destino.row_factory = sqlite3.Row

            origem.backup(destino)

            destino.execute(
                "PRAGMA foreign_keys = ON"
            )

            destino.execute("BEGIN IMMEDIATE")

            try:

                resultado = migrar_campos(
                    destino,
                    chave
                )

                validar_banco(destino)

                validar_campos(
                    origem,
                    destino,
                    chave
                )

                total_tabelas = validar_registros_completos(
                    origem,
                    destino,
                    chave
                )

                total_objetos = validar_estrutura_completa(
                    origem,
                    destino
                )

                financeiro_final = gerar_resumo(
                    analisar_financeiro(destino)
                )

                if financeiro_original != financeiro_final:

                    raise RuntimeError(
                        "Divergencia financeira."
                    )

                destino.commit()

                caminho_candidato = None

                if gerar_arquivo:

                    caminho_candidato = gerar_banco_candidato(
                        origem,
                        destino,
                        chave
                    )

                return {
                    **resultado,
                    "tabelas_validadas": total_tabelas,
                    "objetos_validados": total_objetos,
                    "integridade": True,
                    "dados_preservados": True,
                    "financeiro_preservado": True,
                    "caminho_candidato": caminho_candidato,
                    "modo": (
                        "GERACAO_CANDIDATO"
                        if gerar_arquivo
                        else "SIMULACAO"
                    )
                }

            except Exception:

                destino.rollback()

                raise


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--gerar",
        action="store_true",
        help="Gerar arquivo candidato criptografado"
    )

    args = parser.parse_args()

    print("=" * 60)
    print("SIMULACAO DE MIGRACAO CRIPTOGRAFICA")
    print("=" * 60)

    try:

        resultado = simular_migracao(
            gerar_arquivo=args.gerar
        )

        print("Clientes:", resultado["clientes"])
        print("Cobrancas:", resultado["cobrancas"])

        print("Tabelas validadas:",resultado["tabelas_validadas"])

        print("Integridade: OK")
        print("Campos recuperados: OK")
        print("Indicadores financeiros: OK")

        print("\nSimulacao concluida com sucesso.")
        print("Banco principal preservado.")

        print("Objetos SQL validados:",resultado["objetos_validados"])

        print("Estrutura SQL: OK")

        if resultado["caminho_candidato"]:

            print("\nArquivo candidato gerado:")

            print(resultado["caminho_candidato"])

            print("Validacao do arquivo fisico: OK")

            print("Banco principal nao substituido.")

    except Exception as erro:

        print(
            "Migracao interrompida:",
            type(erro).__name__
        )

        raise SystemExit(1)


if __name__ == "__main__":

    main()