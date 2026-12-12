from banco_dados import conectar



def criar_estrutura(conexao):

    cursor = conexao.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            telefone TEXT,
            email TEXT,
            contato_verificado INTEGER DEFAULT 0,
            ativo INTEGER DEFAULT 1,
            cobranca_bloqueada INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contratos (
            id_contrato INTEGER PRIMARY KEY AUTOINCREMENT,
            id_cliente INTEGER NOT NULL,
            numero_contrato TEXT NOT NULL UNIQUE,
            data_inicio TEXT NOT NULL,
            data_fim TEXT,
            valor_inicial_centavos INTEGER NOT NULL DEFAULT 0
                CHECK (valor_inicial_centavos >= 0),
            valor_mensal_centavos INTEGER NOT NULL DEFAULT 0
                CHECK (valor_mensal_centavos >= 0),
            quantidade_meses INTEGER
                CHECK (quantidade_meses > 0),
            contrato_validado INTEGER NOT NULL DEFAULT 0
                CHECK (contrato_validado IN (0, 1)),
            ativo INTEGER NOT NULL DEFAULT 1
                CHECK (ativo IN (0, 1)),
            FOREIGN KEY (id_cliente)
                REFERENCES clientes(id_cliente)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS parcelas (
            id_parcela INTEGER PRIMARY KEY AUTOINCREMENT,
            id_contrato INTEGER NOT NULL,
            tipo_honorario TEXT NOT NULL
                CHECK (tipo_honorario IN ('INICIAL', 'MENSAL')),
            numero_parcela INTEGER NOT NULL
                CHECK (numero_parcela > 0),
            valor_centavos INTEGER NOT NULL
                CHECK (valor_centavos > 0),
            data_vencimento TEXT NOT NULL,
            cancelada INTEGER NOT NULL DEFAULT 0
                CHECK (cancelada IN (0, 1)),
            contestada INTEGER NOT NULL DEFAULT 0
                CHECK (contestada IN (0, 1)),
            UNIQUE (
                id_contrato,
                tipo_honorario,
                numero_parcela
            ),
            FOREIGN KEY (id_contrato)
                REFERENCES contratos(id_contrato)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pagamentos (
            id_pagamento INTEGER PRIMARY KEY AUTOINCREMENT,
            id_parcela INTEGER NOT NULL,
            valor_centavos INTEGER NOT NULL
                CHECK (valor_centavos > 0),
            data_pagamento TEXT NOT NULL,
            forma_pagamento TEXT NOT NULL
                CHECK (forma_pagamento IN (
                    'PIX',
                    'BOLETO',
                    'TRANSFERENCIA',
                    'CARTAO',
                    'DINHEIRO',
                    'OUTRO'
                )),
            referencia_pagamento TEXT UNIQUE,
            status TEXT NOT NULL DEFAULT 'PENDENTE'
                CHECK (status IN (
                    'PENDENTE',
                    'CONFIRMADO',
                    'ESTORNADO'
                )),
            data_registro TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (id_parcela)
                REFERENCES parcelas(id_parcela)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cobrancas (
            id_cobranca INTEGER PRIMARY KEY AUTOINCREMENT,
            id_parcela INTEGER NOT NULL,
            canal TEXT NOT NULL
                CHECK (canal IN ('WHATSAPP', 'EMAIL')),
            mensagem TEXT,
            saldo_centavos INTEGER NOT NULL
                CHECK (saldo_centavos >= 0),
            status TEXT NOT NULL DEFAULT 'PENDENTE'
                CHECK (status IN (
                    'PENDENTE',
                    'APROVADA',
                    'ENVIADA',
                    'BLOQUEADA',
                    'ERRO',
                    'CANCELADA'
                )),
            motivo_bloqueio TEXT,
            aprovado_por TEXT,
            data_aprovacao TEXT,
            data_envio TEXT,
            data_registro TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (id_parcela)
                REFERENCES parcelas(id_parcela)
        )
    """)


def criar_tabelas():

    conexao = conectar()

    try:

        criar_estrutura(conexao)

        conexao.commit()

    except Exception:

        conexao.rollback()

        raise

    finally:

        conexao.close()

    print(
        "Todas as tabelas foram criadas com sucesso!"
    )



if __name__ == "__main__":
    criar_tabelas()