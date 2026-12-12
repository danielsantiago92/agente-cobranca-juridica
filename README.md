# Agente de Cobrança Jurídica

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Tests](https://img.shields.io/badge/Tests-1047%20passed-brightgreen)
![Version](https://img.shields.io/badge/Version-1.0.0-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-App-red)
![SQLite](https://img.shields.io/badge/Database-SQLite-blue)
![AI](https://img.shields.io/badge/AI-Groq-orange)
![Status](https://img.shields.io/badge/Status-Homologado-green)


## Versão 1.0.0 — Homologação local

## Demonstração do sistema

### Dashboard financeiro

Visão consolidada dos indicadores financeiros, honorários,
pagamentos e inadimplência.

![Dashboard financeiro](docs/imagens/dashboard.png)

### Autenticação e controle de acesso

![Tela de login](docs/imagens/login.png)

### Gestão de clientes

![Gestão de clientes](docs/imagens/clientes.png)

### Controle financeiro

![Controle financeiro](docs/imagens/financeiro.png)

### Agente inteligente de cobrança

![Gestão de cobranças](docs/imagens/cobrancas.png)

### Supervisão e aprovação humana

![Aprovação de cobranças](docs/imagens/aprovacoes.png)

> Todas as informações apresentadas nas imagens são fictícias
> e destinadas exclusivamente à demonstração do sistema.

---


### 1. Apresentação

Sistema inteligente de gestão de honorários advocatícios, desenvolvido para auxiliar escritórios de advocacia no acompanhamento financeiro, identificação de inadimplência e preparação de cobranças responsáveis.

O sistema combina regras determinísticas de negócio, inteligência artificial, segurança da informação e supervisão humana.

### 2. Objetivos

- Gerenciar clientes e contratos.
- Controlar honorários iniciais e mensais.
- Acompanhar parcelas e pagamentos.
- Identificar valores vencidos.
- Preparar mensagens de cobrança.
- Impedir cobranças indevidas.
- Consolidar indicadores financeiros.
- Proteger informações pessoais e financeiras.

### 3. Tecnologias utilizadas

- Python 3.12
- SQLite
- Streamlit
- Groq API
- Fernet
- Windows DPAPI
- Argon2
- OpenPyXL
- Unittest
- Python-dotenv

### 4. Funcionalidades

#### Gestão financeira

- Cadastro e consulta de clientes.
- Controle de contratos e honorários.
- Acompanhamento de parcelas.
- Registro de pagamentos.
- Cálculo de saldos.
- Identificação de inadimplência.
- Relatórios financeiros.

#### Agente de inteligência artificial

- Classificação das cobranças.
- Seleção de abordagem comunicacional.
- Preparação de mensagens padronizadas.
- Priorização por tempo de atraso.
- Validação das informações financeiras.
- Utilização de abordagem padrão quando a IA estiver indisponível.

A inteligência artificial recebe apenas categorias de atraso autorizadas. Nomes, contatos e valores financeiros não são enviados ao modelo.

#### Conformidade

- Bloqueio de cobranças contestadas.
- Bloqueio de clientes impedidos.
- Bloqueio de cobranças com pagamentos pendentes.
- Controle de horários e frequência de contato.
- Aprovação humana.
- Registro de auditoria.

Esses mecanismos auxiliam na conformidade, mas não substituem a avaliação jurídica do escritório.

### 5. Segurança da informação

O sistema utiliza:

- Criptografia de campos pessoais e mensagens.
- Proteção integral dos arquivos de backup.
- Chave mestra protegida pela DPAPI do Windows.
- Senhas protegidas por Argon2.
- Controle de acesso por perfil.
- Expiração de sessões.
- Bloqueio por tentativas de autenticação.
- Validação de integridade.
- Recuperação controlada do banco.
- Proteção contra sobrescrita indevida.
- Sanitização de relatórios.
- Proteção de informações sensíveis nos logs.

### 6. Perfis de acesso

**Administrador:** gerenciamento completo, aprovação de cobranças, auditoria e administração de usuários.

**Financeiro:** acompanhamento financeiro, clientes, contratos, pagamentos e funcionalidades autorizadas.

**Consulta:** acesso restrito aos indicadores gerais.

### 7. Arquitetura

O sistema é organizado em módulos independentes:

- Interface de apresentação.
- Autenticação e autorização.
- Gestão financeira.
- Regras de conformidade.
- Agente de inteligência artificial.
- Preparação de cobranças.
- Persistência protegida.
- Auditoria.
- Backup e recuperação.

### 8. Principais arquivos

| Arquivo | Responsabilidade |
|---|---|
| dashboard.py | Interface gráfica |
| agente.py | Processamento das cobranças |
| financeiro.py | Análise financeira |
| conformidade.py | Regras de elegibilidade |
| ia.py | Integração com inteligência artificial |
| mensagens.py | Preparação das mensagens |
| aprovacao.py | Aprovação humana |
| automacao.py | Rotinas operacionais |
| banco_dados.py | Conexão com o banco |
| criptografia.py | Proteção criptográfica |
| gerenciar_chaves.py | Gerenciamento da chave mestra |
| backup.py | Criação de backups |
| recuperar_banco.py | Recuperação controlada |
| seguranca_operacional.py | Diagnóstico operacional |
| auditoria.py | Registro de eventos |

### 9. Execução

Ambiente Windows com Python e dependências instaladas.

Ativar o ambiente virtual:

`.\.venv\Scripts\Activate.ps1`

Verificar a segurança operacional:

`python .\seguranca_operacional.py`

Iniciar a interface:

`python -m streamlit run dashboard.py --server.address 127.0.0.1`

### 10. Testes automatizados

Executar:

`python -m unittest discover -s tests -v`

Resultado da homologação:

- Testes executados: 1.047
- Testes aprovados: 1.047
- Falhas: 0
- Erros: 0
- Taxa de aprovação: 100%

Também foram realizados testes integrados de migração, backup, recuperação e substituição controlada do banco.

### 11. Restrições operacionais

- A versão atual destina-se à homologação local.
- O envio automático de cobranças reais não está habilitado.
- A aprovação humana deve ser respeitada.
- O acesso ao computador e ao sistema de arquivos deve ser restrito.
- O banco operacional possui criptografia de campos, não criptografia integral do arquivo.
- A recuperação depende da disponibilidade da chave e dos registros necessários.
- A recuperação completa após perda do computador ainda não foi homologada.
- A conformidade jurídica deve ser revisada antes da utilização com clientes reais.

### 12. Privacidade

Não compartilhar publicamente:

- Banco de dados.
- Backups.
- Chaves criptográficas.
- Arquivos de recuperação.
- Credenciais.
- Arquivos de configuração com segredos.
- Logs e relatórios contendo informações confidenciais.

### 13. Status do projeto

Versão local funcional, com testes automatizados aprovados e mecanismos de segurança, backup e recuperação validados nos cenários homologados.

### 14. Autor

Daniel Santiago

Projeto de desenvolvimento de um agente inteligente de cobrança jurídica.