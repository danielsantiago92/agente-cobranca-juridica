
from email.message import EmailMessage
from email import policy
from pathlib import Path

from clientes import validar_email

from banco_dados import conectar

from comunicacao import preparar_comunicacoes

from auditoria import (
    criar_tabela_auditoria,
    registrar_evento
)


from seguranca_operacional import (
    exigir_seguranca_operacional
)


PASTA_EMAILS = (
    Path(__file__).resolve().parent / "emails"
)

def montar_email(destinatario, mensagem):

    destinatario = validar_email(destinatario)

    if not destinatario:

        raise ValueError(
            "Destinatário não informado."
        )

    if not mensagem or not mensagem.strip():

        raise ValueError(
            "Mensagem não informada."
        )

    email = EmailMessage()

    email["From"] = "financeiro@example.com"

    email["To"] = destinatario

    email["Subject"] = (
        "Comunicação administrativa"
    )

    email.set_content(mensagem)

    return email

def salvar_email(email, id_cobranca):

    exigir_seguranca_operacional()

    if (
        not isinstance(id_cobranca, int)
        or id_cobranca <= 0
    ):

        raise ValueError("ID inválido.")

    PASTA_EMAILS.mkdir(exist_ok=True)

    caminho = (
        PASTA_EMAILS
        / f"cobranca_{id_cobranca}.eml"
    )

    caminho.write_bytes(
        email.as_bytes(policy=policy.SMTP)
    )

    return caminho


def preparar_email_cobranca(
    conexao,
    id_cobranca,
    responsavel
):

    exigir_seguranca_operacional()

    if not responsavel.strip():

        raise ValueError(
            "Informe o responsável."
        )

    comunicacoes = preparar_comunicacoes(
        conexao
    )

    cobranca = next(
        (
            c for c in comunicacoes
            if c["id_cobranca"] == id_cobranca
        ),
        None
    )

    if cobranca is None:

        return "Cobrança aprovada não encontrada."

    if cobranca["canal"] != "EMAIL":

        registrar_evento(
            conexao,
            id_cobranca,
            "BLOQUEIO",
            responsavel,
            "Cobrança não aprovada para o canal e-mail."
        )

        return "Cobrança não autorizada para e-mail."

    if not cobranca["comunicacao_permitida"]:

        motivo = cobranca["motivo_comunicacao"]

        registrar_evento(
            conexao,
            id_cobranca,
            "BLOQUEIO",
            responsavel,
            f"Tentativa de gerar e-mail: {motivo}"
        )

        return f"E-mail bloqueado: {motivo}"

    email = montar_email(
        cobranca["email"],
        cobranca["mensagem"]
    )

    caminho = salvar_email(
        email,
        id_cobranca
    )

    registrar_evento(
        conexao,
        id_cobranca,
        "SIMULACAO",
        responsavel,
        "Rascunho de e-mail criado. Nenhum envio realizado."
    )

    return f"Rascunho criado: {caminho}"



def main():

    exigir_seguranca_operacional()

    conexao = conectar()
    try:

        criar_tabela_auditoria(conexao)

        conexao.commit()

        print("\n=== CENTRAL DE EMAIL ===\n")

        id_informado = input(
            "ID da cobrança: "
        ).strip()

        if not id_informado.isdecimal():

            print("ID inválido.")

            return

        id_cobranca = int(id_informado)

        responsavel = input(
            "Nome do responsável: "
        ).strip()

        conexao.execute("BEGIN IMMEDIATE")

        resultado = preparar_email_cobranca(
            conexao,
            id_cobranca,
            responsavel
        )

        conexao.commit()

        print(resultado)

        print("Nenhum e-mail foi enviado.")

    except Exception as erro:

        conexao.rollback()

        print(f"Erro: {erro}")

    finally:

        conexao.close()


if __name__ == "__main__":

    main()

