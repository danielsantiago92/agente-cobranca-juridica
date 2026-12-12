import logging

from pathlib import Path
from datetime import datetime

from banco_dados import conectar

from financeiro import (
    analisar_financeiro,
    gerar_resumo,
    formatar_moeda
)

from conformidade import analisar_conformidade

from agente import preparar_tarefas

from cobrancas import (
    criar_indice,
    salvar_tarefas
)

from relatorio import gerar_relatorio

from auditoria import criar_tabela_auditoria

from backup import (
    criar_backup,
    limpar_backups_antigos
)

from logs_seguros import FormatadorSeguro

from seguranca_operacional import (
    exigir_seguranca_operacional
)


PASTA_LOGS = (
    Path(__file__).resolve().parent / "logs"
)

PASTA_LOGS.mkdir(exist_ok=True)



def configurar_logs():

    pasta_logs = (
        Path(__file__).resolve().parent / "logs"
    )

    pasta_logs.mkdir(exist_ok=True)

    arquivo_log = pasta_logs / "automacao.log"

    formatador = FormatadorSeguro(
        "%(asctime)s - %(levelname)s - %(message)s"
    )

    handler_arquivo = logging.FileHandler(
        arquivo_log,
        encoding="utf-8"
    )

    handler_terminal = logging.StreamHandler()

    handler_arquivo.setFormatter(
        formatador
    )

    handler_terminal.setFormatter(
        formatador
    )

    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            handler_arquivo,
            handler_terminal
        ],
        force=True
    )


def executar_backup():

    logging.info(
        "Iniciando backup de segurança."
    )

    arquivo = criar_backup()

    tamanho = arquivo.stat().st_size / 1024

    logging.info(
        "Backup validado: %s",
        arquivo.name
    )

    logging.info(
        "Tamanho do backup: %.2f KB",
        tamanho
    )

    removidos = limpar_backups_antigos()

    logging.info(
        "Backups antigos removidos: %s",
        removidos
    )

    return arquivo


def executar_automacao():

    try:
        exigir_seguranca_operacional()

    except PermissionError:

        logging.error(
            "Automacao bloqueada pela seguranca operacional."
        )

        return False

    inicio = datetime.now()

    logging.info(
        "Iniciando rotina do agente."
    )

    conexao = conectar()

    try:

        executar_backup()

        criar_indice(conexao)

        criar_tabela_auditoria(conexao)

        conexao.commit()

        logging.info(
            "Consultando situação financeira."
        )

        parcelas = analisar_financeiro(
            conexao
        )

        resumo = gerar_resumo(parcelas)

        logging.info(
            "Analisando conformidade."
        )

        parcelas = analisar_conformidade(
            parcelas
        )

        elegiveis = [

            p for p in parcelas

            if p["cobranca_permitida"]

        ]

        logging.info(
            "Parcelas elegíveis: %s",
            len(elegiveis)
        )

        logging.info(
            "Preparando novas cobranças."
        )

        tarefas = preparar_tarefas(
            conexao,
            parcelas
        )

        conexao.execute("BEGIN IMMEDIATE")

        quantidade = salvar_tarefas(
            conexao,
            tarefas
        )

        conexao.commit()

        logging.info(
            "Novas cobranças registradas: %s",
            quantidade
        )

        logging.info(
            "Gerando relatório financeiro."
        )

        caminho = gerar_relatorio(conexao)

        logging.info(
            "Relatório criado: %s",
            caminho.name
        )

        logging.info(
            "Total contratado: %s",
            formatar_moeda(
                resumo["total_contratado"]
            )
        )

        logging.info(
            "Total recebido: %s",
            formatar_moeda(
                resumo["total_recebido"]
            )
        )

        logging.info(
            "Saldo devedor total: %s",
            formatar_moeda(
                resumo["saldo_total"]
            )
        )

        logging.info(
            "Saldo vencido: %s",
            formatar_moeda(
                resumo["saldo_vencido"]
            )
        )

        logging.info(
            "Nenhuma mensagem foi enviada."
        )

        return True

    except Exception:

        conexao.rollback()

        logging.exception(
            "Falha durante a automação."
        )

        return False

    finally:

        conexao.close()

        duracao = (
            datetime.now() - inicio
        ).total_seconds()

        logging.info(
            "Tempo de execução: %.2f segundos.",
            duracao
        )


def main():

    configurar_logs()

    sucesso = executar_automacao()

    if sucesso:

        logging.info(
            "Rotina finalizada com sucesso."
        )

    else:

        logging.error(
            "Rotina finalizada com falhas."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    main()


