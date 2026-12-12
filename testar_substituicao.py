
import sqlite3
import tempfile

from pathlib import Path
from contextlib import closing

from substituir_banco import selecionar_recuperado

from restaurar_backup import (
    abrir_backup_protegido,
    validar_banco,
    TABELAS_OBRIGATORIAS
)

from aplicar_migracao import (
    calcular_hash,
    substituir_arquivo_validado
)

from banco_dados import CAMINHO_BANCO

from financeiro import (
    analisar_financeiro,
    gerar_resumo
)


def criar_banco_teste(arquivo):

    with closing(sqlite3.connect(arquivo)) as conexao:

        for tabela in sorted(TABELAS_OBRIGATORIAS):

            conexao.execute(f"""
                CREATE TABLE {tabela} (
                    id INTEGER PRIMARY KEY,
                    descricao TEXT
                )
            """)

        conexao.execute("""
            CREATE TABLE seguranca_dados (
                id INTEGER PRIMARY KEY,
                versao INTEGER NOT NULL
            )
        """)

        conexao.execute("""
            INSERT INTO seguranca_dados
            VALUES (1, 1)
        """)

        conexao.execute("""
            INSERT INTO pagamentos (descricao)
            VALUES (?)
        """, ("Pagamento ficticio",))

        conexao.commit()

        validar_banco(conexao)


def simular_perda(arquivo):

    with closing(sqlite3.connect(arquivo)) as conexao:

        conexao.execute("DELETE FROM pagamentos")
        conexao.commit()


def consultar_pagamentos(arquivo):

    with closing(
        sqlite3.connect(
            arquivo.resolve().as_uri() + "?mode=ro",
            uri=True
        )
    ) as conexao:

        validar_banco(conexao)

        return conexao.execute(
            "SELECT COUNT(*) FROM pagamentos"
        ).fetchone()[0]


def executar_teste():

    print("=" * 60)
    print("TESTE CONTROLADO DE SUBSTITUICAO")
    print("=" * 60)

    hash_principal = calcular_hash(CAMINHO_BANCO)

    backup = selecionar_recuperado()
    hash_backup = calcular_hash(backup)

    with abrir_backup_protegido(backup) as conexao:

        resumo = gerar_resumo(
            analisar_financeiro(conexao)
        )

        print("\nBackup real validado em memoria.")
        print("Parcelas:", resumo["total_parcelas"])

    with tempfile.TemporaryDirectory() as pasta:

        pasta = Path(pasta)

        banco_teste = pasta / "escritorio_teste.db"
        candidato = pasta / "candidato.db"

        criar_banco_teste(banco_teste)
        criar_banco_teste(candidato)

        if consultar_pagamentos(banco_teste) != 1:
            raise RuntimeError("Falha na preparacao.")

        simular_perda(banco_teste)

        if consultar_pagamentos(banco_teste) != 0:
            raise RuntimeError("Falha na simulacao de perda.")

        print("Perda simulada: OK")

        hash_danificado = calcular_hash(banco_teste)
        hash_candidato = calcular_hash(candidato)

        substituir_arquivo_validado(
            banco_teste,
            candidato,
            hash_original_esperado=hash_danificado,
            hash_candidato_esperado=hash_candidato
        )

        if consultar_pagamentos(banco_teste) != 1:
            raise RuntimeError("Pagamento nao recuperado.")

        if calcular_hash(banco_teste) != hash_candidato:
            raise RuntimeError("Banco restaurado divergente.")

        if calcular_hash(candidato) != hash_candidato:
            raise RuntimeError("Candidato alterado.")

        print("Substituicao controlada: OK")
        print("Recuperacao do pagamento: OK")
        print("Verificacao SHA-256: OK")
        print("Candidato preservado: OK")

    if pasta.exists():
        raise RuntimeError("Ambiente temporario nao removido.")

    if calcular_hash(CAMINHO_BANCO) != hash_principal:
        raise RuntimeError("Banco principal alterado.")

    if calcular_hash(backup) != hash_backup:
        raise RuntimeError("Backup original alterado.")

    print("\n=== RESULTADO FINAL ===")
    print("Ambiente temporario removido: OK")
    print("Backup original preservado: OK")
    print("Banco principal preservado: OK")
    print("TESTE DE SUBSTITUICAO APROVADO")


if __name__ == "__main__":
    executar_teste()

