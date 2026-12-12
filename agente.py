from banco_dados import conectar
from cobrancas import (
    criar_indice,
    salvar_tarefas,
    consultar_status_cobranca
)
from mensagens import gerar_mensagem_inteligente


from financeiro import (
    analisar_financeiro,
    gerar_resumo,
    formatar_moeda
)

from conformidade import analisar_conformidade
from datetime import date

from seguranca_operacional import (
    exigir_seguranca_operacional
)


def definir_prioridade(dias_atraso):

    if dias_atraso > 30:
        return "REVISAO_HUMANA"

    if dias_atraso > 15:
        return "ALTA"

    if dias_atraso > 7:
        return "MEDIA"

    return "BAIXA"


def gerar_mensagem(parcela):

    nome = parcela["nome"].split()[0]

    valor = formatar_moeda(
        parcela["saldo_centavos"]
    )

    vencimento = date.fromisoformat(
        parcela["data_vencimento"]
    ).strftime("%d/%m/%Y")

    mensagem = (
        f"Olá, {nome}! Tudo bem?\n\n"
        f"Identificamos em nosso controle financeiro "
        f"um saldo em aberto de {valor}, referente "
        f"à parcela com vencimento em {vencimento}.\n\n"
        f"Caso o pagamento já tenha sido realizado, "
        f"pedimos que nos informe para conferência.\n\n"
        f"Estamos à disposição para esclarecimentos.\n\n"
        f"Atenciosamente,\n"
        f"Equipe financeira do escritório."
    )

    return mensagem



def preparar_tarefas(conexao, parcelas):

    exigir_seguranca_operacional()

    tarefas = []

    cache_ia = {}

    for parcela in parcelas:

        if not parcela["cobranca_permitida"]:
            continue

        status = consultar_status_cobranca(
            conexao,
            parcela["id_parcela"]
        )

        if status != "SEM_REGISTRO":
            continue

        prioridade = definir_prioridade(
            parcela["dias_atraso"]
        )

        tarefa = {
            "id_parcela": parcela["id_parcela"],
            "cliente": parcela["nome"],
            "contrato": parcela["numero_contrato"],
            "saldo_centavos": parcela["saldo_centavos"],
            "dias_atraso": parcela["dias_atraso"],
            "prioridade": prioridade,
            "status": "AGUARDANDO_APROVACAO",
            "mensagem": gerar_mensagem_inteligente(
                parcela,
                cache=cache_ia
            )
        }

        tarefas.append(tarefa)

    tarefas.sort(
        key=lambda tarefa: tarefa["dias_atraso"],
        reverse=True
    )

    return tarefas



def exibir_tarefas(tarefas):

    print("\n=== TAREFAS DO AGENTE ===\n")

    for tarefa in tarefas:

        print("=" * 60)

        print("Cliente:", tarefa["cliente"])
        print("Contrato:", tarefa["contrato"])

        print(
            "Saldo:",
            formatar_moeda(tarefa["saldo_centavos"])
        )

        print("Dias de atraso:", tarefa["dias_atraso"])
        print("Prioridade:", tarefa["prioridade"])
        print("Status:", tarefa["status"])

        print("\nMensagem sugerida:\n")
        print(tarefa["mensagem"])

    print("\n" + "=" * 60)
    print("Total de tarefas:", len(tarefas))


def main():

    exigir_seguranca_operacional()

    conexao = conectar()

    try:

        print("\n=== AGENTE DE HONORARIOS ADVOCATICIOS ===")
        print("Data:", date.today().strftime("%d/%m/%Y"))
        print("Modo: SIMULACAO")

        parcelas = analisar_financeiro(conexao)

        resumo = gerar_resumo(parcelas)

        parcelas_analisadas = analisar_conformidade(
            parcelas
        )

        tarefas = preparar_tarefas(
            conexao,
            parcelas_analisadas
        )

        criar_indice(conexao)

        novas_tarefas = salvar_tarefas(
            conexao,
            tarefas
        )

        conexao.commit()

        print(
            "\nNovas tarefas registradas:",
            novas_tarefas
        )

        print("\n=== RESUMO FINANCEIRO ===\n")

        print(
            "Total contratado:",
            formatar_moeda(resumo["total_contratado"])
        )

        print(
            "Total recebido:",
            formatar_moeda(resumo["total_recebido"])
        )

        print(
            "Saldo vencido:",
            formatar_moeda(resumo["saldo_vencido"])
        )

        for tarefa in tarefas:

            tarefa["status"] = consultar_status_cobranca(
                conexao,
                tarefa["id_parcela"]
            )

        tarefas_pendentes = [
            tarefa for tarefa in tarefas
            if tarefa["status"] == "PENDENTE"
        ]

        exibir_tarefas(tarefas_pendentes)

        print("\nNenhuma mensagem foi enviada.")

    finally:
        conexao.close()


if __name__ == "__main__":
    main()

