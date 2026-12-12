
import logging

from automacao import configurar_logs

def main():

    configurar_logs()

    logging.info(
        "=== TESTE DE INTEGRACAO DOS LOGS ==="
    )

    logging.info(
        "Email ficticio: teste@example.com"
    )

    logging.info(
        "senha=SenhaFicticia123"
    )

    logging.info(
        "GROQ_API_KEY=gsk_chaveficticia"
    )

    logging.info(
        "Registros processados: %s",
        7
    )

    logging.info(
        "Teste de integracao concluido."
    )

    logging.shutdown()

if __name__ == "__main__":

    main()

    