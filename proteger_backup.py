import os
import sqlite3

from pathlib import Path
from contextlib import closing

from criptografia import criar_criptografador

from gerenciar_chaves import carregar_chave_mestra

from restaurar_backup import validar_banco

from aplicar_migracao import obter_pasta_migracao


def proteger_dados_backup(original, destino):

    destino = Path(destino).resolve()

    if destino.suffix.lower() != ".enc":

        raise ValueError(
            "Formato de destino invalido."
        )

    chave = carregar_chave_mestra()

    criptografador = criar_criptografador(chave)

    protegido = criptografador.encrypt(original)

    recuperado = criptografador.decrypt(protegido)

    if original != recuperado:

        raise RuntimeError(
            "Falha na recuperacao do backup."
        )

    with closing(
        sqlite3.connect(":memory:")
    ) as conexao:

        conexao.deserialize(recuperado)

        validar_banco(conexao)

    criado = False

    try:

        with destino.open("xb") as saida:

            criado = True

            saida.write(protegido)

            saida.flush()

            os.fsync(saida.fileno())

        if criptografador.decrypt(
            destino.read_bytes()
        ) != original:

            raise RuntimeError(
                "Arquivo protegido divergente."
            )

    except BaseException:

        if criado:

            destino.unlink(missing_ok=True)

        raise

    return destino


def proteger_backup(arquivo):

    arquivo = Path(arquivo).resolve()

    if not arquivo.is_file():

        raise FileNotFoundError(
            "Backup nao encontrado."
        )

    return proteger_dados_backup(
        arquivo.read_bytes(),
        arquivo.with_suffix(".enc")
    )



def recuperar_backup_protegido(arquivo):

    arquivo = Path(arquivo).resolve()

    if not arquivo.is_file():

        raise FileNotFoundError(
            "Backup protegido nao encontrado."
        )

    if arquivo.suffix.lower() != ".enc":

        raise ValueError(
            "Formato de backup invalido."
        )

    chave = carregar_chave_mestra()

    criptografador = criar_criptografador(chave)

    recuperado = criptografador.decrypt(
        arquivo.read_bytes()
    )

    with closing(
        sqlite3.connect(":memory:")
    ) as conexao:

        conexao.deserialize(recuperado)

        validar_banco(conexao)

    return recuperado

    

def main():

    pasta = obter_pasta_migracao() / "backup_legado"

    arquivos = sorted(
        pasta.glob("escritorio_legado_*.db"),
        reverse=True
    )

    if not arquivos:

        raise FileNotFoundError(
            "Nenhum backup legado encontrado."
        )

    resultado = proteger_backup(arquivos[0])

    print("=" * 60)
    print("PROTECAO DO BACKUP")
    print("=" * 60)

    print("Arquivo:", resultado.name)

    print("Criptografia: OK")
    print("Recuperacao em memoria: OK")
    print("Integridade: OK")
    print("Backup original preservado.")


if __name__ == "__main__":

    main()

    