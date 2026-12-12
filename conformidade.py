
from banco_dados import conectar
from financeiro import analisar_financeiro, formatar_moeda


def verificar_conformidade(parcela):

    if parcela["cancelada"]:
        return False, "Parcela cancelada"

    if not parcela["cliente_ativo"]:
        return False, "Cliente inativo"

    if not parcela["contrato_ativo"]:
        return False, "Contrato inativo"

    if not parcela["contrato_validado"]:
        return False, "Contrato não validado"

    if parcela["cobranca_bloqueada"]:
        return False, "Cliente com cobrança bloqueada"

    if parcela["contestada"]:
        return False, "Parcela contestada"

    if not parcela["contato_verificado"]:
        return False, "Contato não verificado"

    if parcela["valor_pendente"] > 0:
        return False, "Pagamento aguardando confirmação"

    if parcela["valor_estornado"] > 0:
        return False, "Pagamento estornado exige análise"

    if parcela["valor_pago"] > parcela["valor_centavos"]:
        return False, "Pagamento excedente exige análise"

    if parcela["saldo_centavos"] <= 0:
        return False, "Parcela sem saldo devedor"

    if parcela["dias_atraso"] <= 0:
        return False, "Parcela ainda não vencida"

    return True, "Elegível para preparação de cobrança"


def analisar_conformidade(parcelas):
    resultado = []

    for parcela in parcelas:
        registro = dict(parcela)

        permitido, motivo = verificar_conformidade(
            registro
        )

        registro["cobranca_permitida"] = permitido
        registro["motivo_conformidade"] = motivo

        resultado.append(registro)

    return resultado


def main():
    conexao = conectar()

    try:
        parcelas = analisar_financeiro(conexao)
        resultado = analisar_conformidade(parcelas)

        total_permitido = 0
        total_bloqueado = 0

        print("\n=== ANÁLISE DE CONFORMIDADE ===\n")

        for parcela in resultado:

            if parcela["dias_atraso"] <= 0:
                continue

            saldo = parcela["saldo_centavos"]

            if parcela["cobranca_permitida"]:
                status = "ELEGÍVEL"
                total_permitido += saldo

            else:
                status = "BLOQUEADA"
                total_bloqueado += saldo

            print(
                parcela["nome"],
                "|",
                formatar_moeda(saldo),
                "|",
                status,
                "|",
                parcela["motivo_conformidade"]
            )

        print("\n=== RESUMO DE CONFORMIDADE ===\n")

        print(
            "Saldo elegível:",
            formatar_moeda(total_permitido)
        )

        print(
            "Saldo bloqueado:",
            formatar_moeda(total_bloqueado)
        )

    finally:
        conexao.close()


if __name__ == "__main__":
    main()
