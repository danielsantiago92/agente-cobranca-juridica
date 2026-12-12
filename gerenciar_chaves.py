import os
from pathlib import Path

from criptografia import (
    gerar_chave,
    criar_criptografador,
    criptografar_texto,
    descriptografar_texto,
)
from armazenamento_chave import (
    proteger_chave,
    recuperar_chave,
    chave_esta_protegida,
    validar_protecao,
)


def obter_pasta_seguranca():
    pasta_local = os.environ.get("LOCALAPPDATA")
    if not pasta_local:
        raise RuntimeError("LOCALAPPDATA não encontrado.")
    return Path(pasta_local) / "AgenteCobrancaJuridica" / "seguranca"


def obter_caminho_chave():
    return obter_pasta_seguranca() / "chave_mestra.key"


def chave_existe():
    return obter_caminho_chave().is_file()


def criar_chave_mestra(*, inicializacao_autorizada=False):
    return criar_chave_protegida(
        inicializacao_autorizada=inicializacao_autorizada
    )


def carregar_chave_mestra():
    return carregar_chave_protegida()


def validar_chave_mestra():
    return validar_chave_protegida()


def carregar_chave_protegida():
    arquivo = obter_caminho_chave()
    if not arquivo.is_file():
        raise FileNotFoundError("Chave mestra não encontrada.")
    conteudo = arquivo.read_bytes()
    if not chave_esta_protegida(conteudo):
        raise ValueError("A chave mestra não está protegida pela DPAPI.")
    return recuperar_chave(conteudo)


def criar_chave_protegida(*, inicializacao_autorizada=False):
    if inicializacao_autorizada is not True:
        raise PermissionError("Inicializacao da chave mestra nao autorizada.")
    arquivo = obter_caminho_chave()
    if arquivo.exists():
        raise FileExistsError("Ja existe uma chave mestra.")

    from controle_inicializacao import controlar_inicializacao
    from bloqueio_inicializacao import verificar_inicializacao

    verificar_inicializacao(
        inicializacao_autorizada=inicializacao_autorizada
    )
    with controlar_inicializacao(
        inicializacao_autorizada=inicializacao_autorizada
    ):
        return _criar_chave_protegida(
            inicializacao_autorizada=inicializacao_autorizada
        )


def _criar_chave_protegida(*, inicializacao_autorizada=False):
    if inicializacao_autorizada is not True:
        raise PermissionError("Inicializacao da chave mestra nao autorizada.")
    arquivo = obter_caminho_chave()
    if arquivo.exists():
        raise FileExistsError("Ja existe uma chave mestra.")

    from bloqueio_inicializacao import verificar_inicializacao

    verificar_inicializacao(
        inicializacao_autorizada=inicializacao_autorizada
    )
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    chave = gerar_chave()
    protegido = proteger_chave(chave)
    if not validar_protecao(chave, protegido):
        raise RuntimeError("Falha na protecao da chave.")

    from registro_instalacao import criar_registro

    criar_registro(registro_autorizado=True)
    criado = False
    try:
        with arquivo.open("xb") as destino:
            criado = True
            destino.write(protegido)
            destino.flush()
            os.fsync(destino.fileno())
        recuperada = carregar_chave_protegida()
        if recuperada != chave:
            raise RuntimeError("Falha na validacao da chave.")
    except Exception:
        if criado:
            arquivo.unlink(missing_ok=True)
        raise
    return arquivo


def validar_chave_protegida():
    chave = carregar_chave_protegida()
    texto = "Validacao interna DPAPI"
    criptografado = criptografar_texto(texto, chave)
    recuperado = descriptografar_texto(criptografado, chave)
    return recuperado == texto


def consultar_estado_armazenamento():
    arquivo = obter_caminho_chave()
    if not arquivo.exists():
        return "AUSENTE"
    if not arquivo.is_file():
        raise ValueError("Caminho da chave mestra invalido.")
    conteudo = arquivo.read_bytes()
    if chave_esta_protegida(conteudo):
        recuperar_chave(conteudo)
        return "DPAPI"
    criar_criptografador(conteudo)
    return "LEGADO"


def main():
    print("\n=== GERENCIAMENTO DE CHAVES ===\n")
    estado = consultar_estado_armazenamento()
    print(f"Estado de armazenamento: {estado}")
    if estado == "AUSENTE":
        print("Nenhuma chave mestra encontrada.")
        print("Criacao automatica bloqueada.")
        print("Nenhuma nova chave foi criada.")
        print("Se esta instalacao ja possui dados, "
              "utilize a recuperacao da chave original.")
        print("Uma nova instalacao exige inicializacao especifica.")
        return 1
    if estado == "LEGADO":
        print("Chave mestra existente localizada.")
        print("Formato legado identificado.")
        print("Migracao para DPAPI necessaria.")
        print("Nenhuma nova chave foi criada.")
        print("Chave original preservada.")
        return 1
    if estado != "DPAPI":
        raise RuntimeError("Estado de armazenamento desconhecido.")
    print("Chave mestra existente localizada.")
    print("Nenhuma nova chave foi criada.")
    print(f"Local: {obter_caminho_chave()}")
    if not validar_chave_mestra():
        raise RuntimeError("Falha na validacao da chave.")
    print("Chave mestra validada com sucesso.")
    print("Protecao DPAPI confirmada.")
    print("Conteudo da chave protegido da exibicao.")
    print("\nOperacao concluida.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, TypeError, RuntimeError, OSError) as erro:
        print(f"Falha no gerenciamento: {type(erro).__name__}")
        raise SystemExit(1)
