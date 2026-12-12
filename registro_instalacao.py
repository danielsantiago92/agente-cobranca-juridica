import os
import json

from datetime import datetime, timezone
from uuid import uuid4, UUID

from estado_instalacao import (
    obter_caminho_registro
)


VERSAO_REGISTRO = 1


def gerar_registro():

    return {

        "versao": VERSAO_REGISTRO,

        "sistema": "AgenteCobrancaJuridica",

        "id_instalacao": str(uuid4()),

        "registrado_em": datetime.now(
            timezone.utc
        ).isoformat()
    }


def validar_registro(registro):

    if not isinstance(registro, dict):

        raise ValueError(
            "Formato de registro invalido."
        )

    campos_esperados = {

        "versao",

        "sistema",

        "id_instalacao",

        "registrado_em"
    }

    if set(registro) != campos_esperados:

        raise ValueError(
            "Campos do registro invalidos."
        )

    if (
        type(registro["versao"]) is not int
        or registro["versao"] != VERSAO_REGISTRO
    ):

        raise ValueError(
            "Versao de registro invalida."
        )

    if registro["sistema"] != "AgenteCobrancaJuridica":

        raise ValueError(
            "Sistema de registro invalido."
        )

    identificador = registro["id_instalacao"]

    if not isinstance(identificador, str):

        raise ValueError(
            "Identificador invalido."
        )

    identificador_uuid = UUID(identificador)

    if identificador_uuid.version != 4:

        raise ValueError(
            "Versao do identificador invalida."
        )

    if not isinstance(
        registro["registrado_em"],
        str
    ):

        raise ValueError(
            "Data de registro invalida."
        )

    data = datetime.fromisoformat(
        registro["registrado_em"]
    )

    if (
        data.tzinfo is None
        or data.utcoffset() != timezone.utc.utcoffset(None)
    ):

        raise ValueError(
            "Data deve estar em UTC."
        )

    return True


def carregar_registro():

    arquivo = obter_caminho_registro()

    if not arquivo.is_file():

        raise FileNotFoundError(
            "Registro de instalacao indisponivel."
        )

    with arquivo.open(
        "r",
        encoding="utf-8"
    ) as origem:

        registro = json.load(origem)

    validar_registro(registro)

    return registro


def criar_registro(
    *,
    registro_autorizado=False
):

    if registro_autorizado is not True:

        raise PermissionError(
            "Criacao de registro nao autorizada."
        )

    arquivo = obter_caminho_registro()

    if arquivo.exists():

        raise FileExistsError(
            "Registro de instalacao ja existente."
        )

    registro = gerar_registro()

    validar_registro(registro)

    arquivo.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    criado = False

    try:

        with arquivo.open(
            "x",
            encoding="utf-8"
        ) as destino:

            criado = True

            json.dump(
                registro,
                destino,
                indent=4,
                ensure_ascii=False
            )

            destino.flush()

            os.fsync(
                destino.fileno()
            )

        recuperado = carregar_registro()

        if recuperado != registro:

            raise RuntimeError(
                "Falha na validacao do registro."
            )

    except Exception:

        if criado:

            arquivo.unlink(
                missing_ok=True
            )

        raise

    return arquivo


def garantir_registro_instalacao(
    *,
    registro_autorizado=False
):

    if registro_autorizado is not True:

        raise PermissionError(
            "Operacao de registro nao autorizada."
        )

    arquivo = obter_caminho_registro()

    try:

        arquivo.lstat()

    except FileNotFoundError:

        criar_registro(
            registro_autorizado=True
        )

    carregar_registro()

    return arquivo


def consultar_estado_registro():

    arquivo = obter_caminho_registro()

    try:

        arquivo.lstat()

    except FileNotFoundError:

        return "AUSENTE"

    except OSError:

        return "INACESSIVEL"

    try:

        carregar_registro()

    except (ValueError, TypeError):

        return "INVALIDO"

    except OSError:

        return "INACESSIVEL"

    return "VALIDO"

def obter_caminho_versao_obrigatoria():

    return obter_caminho_registro().with_name(
        "versao_criptografia.json"
    )


def consultar_versao_obrigatoria():

    arquivo = obter_caminho_versao_obrigatoria()

    try:

        with arquivo.open(
            "r",
            encoding="utf-8"
        ) as origem:

            dados = json.load(origem)

    except FileNotFoundError:

        return 0

    registro = carregar_registro()

    if (
        not isinstance(dados, dict)
        or set(dados) != {
            "id_instalacao",
            "versao_minima"
        }
        or dados["id_instalacao"] != registro["id_instalacao"]
        or type(dados["versao_minima"]) is not int
        or dados["versao_minima"] != 1
    ):

        raise RuntimeError(
            "Controle de criptografia invalido."
        )

    return 1


def exigir_criptografia_permanente(
    *,
    operacao_autorizada=False
):

    if operacao_autorizada is not True:

        raise PermissionError(
            "Operacao nao autorizada."
        )

    registro = carregar_registro()

    if consultar_versao_obrigatoria() == 1:

        return obter_caminho_versao_obrigatoria()

    arquivo = obter_caminho_versao_obrigatoria()

    dados = {
        "id_instalacao": registro["id_instalacao"],
        "versao_minima": 1
    }

    with arquivo.open(
        "x",
        encoding="utf-8"
    ) as destino:

        json.dump(
            dados,
            destino,
            indent=4
        )

        destino.flush()
        os.fsync(destino.fileno())

    if consultar_versao_obrigatoria() != 1:

        raise RuntimeError(
            "Falha no controle de criptografia."
        )

    return arquivo

    