from datetime import timezone
from datetime import datetime, timedelta, time

HORA_INICIAL = time(9, 0)

HORA_FINAL = time(17, 0)

INTERVALO_MINIMO_DIAS = 10

MAX_CONTATOS_30_DIAS = 2

def verificar_horario(agora=None):

    if agora is None:

        agora = datetime.now()

    if agora.weekday() >= 5:

        return False, "Final de semana."

    if not HORA_INICIAL <= agora.time() < HORA_FINAL:

        return False, "Fora do horário permitido."

    return True, "Horário permitido."

def consultar_contatos(conexao, id_cliente):

    return conexao.execute("""
        SELECT cb.data_envio

        FROM cobrancas cb

        INNER JOIN parcelas p
            ON cb.id_parcela = p.id_parcela

        INNER JOIN contratos ct
            ON p.id_contrato = ct.id_contrato

        WHERE ct.id_cliente = ?

        AND cb.status = 'ENVIADA'

        ORDER BY cb.data_envio DESC

    """, (id_cliente,)).fetchall()

def verificar_frequencia(
    conexao,
    id_cliente,
    agora=None
):

    if agora is None:

        agora = datetime.now(timezone.utc).replace(tzinfo=None)

    contatos = consultar_contatos(
        conexao,
        id_cliente
    )

    datas = []

    for contato in contatos:

        if not contato["data_envio"]:

            return False, "Histórico de envio incompleto."

        try:

            data_envio = datetime.fromisoformat(
                contato["data_envio"]
            )

        except ValueError:

            return False, "Data de envio inválida."

        if data_envio.tzinfo is not None:

            return False, "Formato de data inesperado."

        if data_envio > agora:

            return False, "Data de envio futura."

        datas.append(data_envio)

    if not datas:

        return True, "Nenhum contato anterior."

    ultimo_contato = max(datas)

    intervalo = agora - ultimo_contato

    if intervalo < timedelta(
        days=INTERVALO_MINIMO_DIAS
    ):

        return False, "Intervalo mínimo não atingido."

    limite = agora - timedelta(days=30)

    contatos_recentes = sum(
        1 for data in datas
        if data >= limite
    )

    if contatos_recentes >= MAX_CONTATOS_30_DIAS:

        return False, "Limite de contatos atingido."

    return True, "Frequência permitida."

def main():

    print("\n=== POLITICA DE CONTATO ===\n")

    agora = datetime.now()

    print(
        "Data:",
        agora.strftime("%d/%m/%Y")
    )

    print(
        "Horário:",
        agora.strftime("%H:%M:%S")
    )

    permitido, motivo = verificar_horario(agora)

    if permitido:

        print("Resultado: PERMITIDO")

    else:

        print("Resultado: BLOQUEADO")

    print("Motivo:", motivo)

if __name__ == "__main__":

    main()

    