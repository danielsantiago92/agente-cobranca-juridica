from persistencia_protegida import preparar_leitura
from banco_dados import conectar

from financeiro import (
    analisar_financeiro,
    formatar_moeda
)

from conformidade import verificar_conformidade
from mensagens import validar_mensagem

from politica_contato import (
    verificar_horario,
    verificar_frequencia
)

from seguranca_operacional import (
    exigir_seguranca_operacional
)


def consultar_aprovadas(conexao):

    registros = conexao.execute("""
        SELECT
            cb.id_cobranca,
            cb.id_parcela,
            cb.canal,
            cb.mensagem,
            cb.saldo_centavos,
            cb.status,
            cb.aprovado_por,
            cb.data_aprovacao,
            c.id_cliente,
            c.nome,
            c.telefone,
            c.email

        FROM cobrancas cb

        INNER JOIN parcelas p
            ON cb.id_parcela = p.id_parcela

        INNER JOIN contratos ct
            ON p.id_contrato = ct.id_contrato

        INNER JOIN clientes c
            ON ct.id_cliente = c.id_cliente

        WHERE cb.status = 'APROVADA'

        ORDER BY cb.id_cobranca

    """).fetchall()

    return preparar_leitura(
        conexao,
        registros
    )

def validar_envio(cobranca, parcela):

    if cobranca["status"] != "APROVADA":

        return False, "Cobrança não aprovada."

    if not cobranca["aprovado_por"]:

        return False, "Responsável não identificado."

    if not cobranca["data_aprovacao"]:

        return False, "Data de aprovação ausente."

    if parcela is None:

        return False, "Parcela não encontrada."

    permitido, motivo = verificar_conformidade(
        parcela
    )

    if not permitido:

        return False, motivo

    if (
        cobranca["saldo_centavos"]
        != parcela["saldo_centavos"]
    ):

        return False, "Saldo devedor alterado."

    if not validar_mensagem(
        parcela,
        cobranca["mensagem"]
    ):

        return False, "Mensagem inválida."

    return True, "Validação financeira aprovada."

def validar_destinatario(cobranca):

    canal = cobranca["canal"]

    if canal == "WHATSAPP":

        telefone = cobranca["telefone"]

        if not telefone or not telefone.strip():

            return False, "Telefone não cadastrado."

    elif canal == "EMAIL":

        email = cobranca["email"]

        if not email or not email.strip():

            return False, "E-mail não cadastrado."

    else:

        return False, "Canal inválido."

    return True, "Destinatário cadastrado."

def validar_politica_contato(conexao, cobranca):

    permitido, motivo = verificar_horario()

    if not permitido:

        return False, motivo

    permitido, motivo = verificar_frequencia(
        conexao,
        cobranca["id_cliente"]
    )

    if not permitido:

        return False, motivo

    return True, "Política de contato respeitada."



def simular_envios(conexao):

    exigir_seguranca_operacional()

    cobrancas = consultar_aprovadas(conexao)

    parcelas = analisar_financeiro(conexao)

    mapa_parcelas = {
        p["id_parcela"]: p
        for p in parcelas
    }

    resumo = {
        "analisadas": 0,
        "simuladas": 0,
        "bloqueadas": 0
    }

    for cobranca in cobrancas:

        resumo["analisadas"] += 1

        print("\n" + "=" * 60)

        print("ID:", cobranca["id_cobranca"])
        print("Cliente:", cobranca["nome"])
        print("Canal:", cobranca["canal"])

        print(
            "Saldo:",
            formatar_moeda(
                cobranca["saldo_centavos"]
            )
        )

        parcela = mapa_parcelas.get(
            cobranca["id_parcela"]
        )

        permitido, motivo = validar_envio(
            cobranca,
            parcela
        )

        if not permitido:

            print("Resultado: BLOQUEADO")
            print("Motivo:", motivo)

            resumo["bloqueadas"] += 1

            continue

        permitido, motivo = validar_destinatario(
            cobranca
        )

        if not permitido:

            print("Resultado: BLOQUEADO")
            print("Motivo:", motivo)

            resumo["bloqueadas"] += 1

            continue

        permitido, motivo = validar_politica_contato(
            conexao,
            cobranca
        )

        if not permitido:

            print("Resultado: BLOQUEADO")
            print("Motivo:", motivo)

            resumo["bloqueadas"] += 1

            continue

        print("Resultado: SIMULADO")

        print("\nMensagem:\n")

        print(cobranca["mensagem"])

        resumo["simuladas"] += 1

    return resumo

def main():

    exigir_seguranca_operacional()

    conexao = conectar()

    try:

        print("\n=== MOTOR DE ENVIO ===")

        print("Modo: SIMULACAO")

        resumo = simular_envios(conexao)

        print("\n=== RESUMO ===\n")

        print(
            "Cobranças analisadas:",
            resumo["analisadas"]
        )

        print(
            "Envios simulados:",
            resumo["simuladas"]
        )

        print(
            "Envios bloqueados:",
            resumo["bloqueadas"]
        )

        print("\nNenhuma mensagem real foi enviada.")

    finally:

        conexao.close()

if __name__ == "__main__":

    main()

    