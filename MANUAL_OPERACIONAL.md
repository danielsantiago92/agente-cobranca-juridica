# Manual Operacional
## Agente de Cobrança Jurídica — Versão 1.0.0

### 1. Objetivo

Orientar os responsáveis pelo escritório na utilização do sistema inteligente de gestão de honorários advocatícios.

### 2. Inicialização do sistema

Abrir o PowerShell na pasta do projeto.

Ativar o ambiente virtual:

`.\.venv\Scripts\Activate.ps1`

Verificar a segurança operacional:

`python .\seguranca_operacional.py`

O resultado esperado é:

- Sistema operacional: SIM
- Diagnóstico: SISTEMA_OPERACIONAL

Caso o sistema indique bloqueio, interromper a operação e comunicar o responsável técnico.

Iniciar o dashboard:

`python -m streamlit run dashboard.py --server.address 127.0.0.1`

Acessar pelo navegador:

http://127.0.0.1:8501

### 3. Autenticação

Cada funcionário deverá utilizar suas próprias credenciais.

É proibido compartilhar senhas ou utilizar a conta de outro funcionário.

A sessão expira após 30 minutos de inatividade ou oito horas de duração.

### 4. Perfis de acesso

**Administrador**

- Administração de usuários.
- Aprovação de cobranças.
- Consulta de auditoria.
- Gerenciamento das funcionalidades administrativas.

**Financeiro**

- Consulta e gestão financeira.
- Acompanhamento de clientes.
- Controle de contratos e pagamentos.
- Preparação de cobranças.
- Consulta de relatórios autorizados.

**Consulta**

- Visualização dos indicadores gerais.

### 5. Rotina diária

1. Verificar a segurança operacional.
2. Acessar o dashboard.
3. Conferir os indicadores financeiros.
4. Atualizar os pagamentos recebidos.
5. Verificar parcelas vencidas.
6. Identificar pagamentos pendentes e contestações.
7. Processar as cobranças elegíveis.
8. Revisar as mensagens preparadas.
9. Encaminhar cobranças para aprovação humana.
10. Conferir os relatórios e registros operacionais.

### 6. Gestão financeira

Antes de preparar qualquer cobrança, verificar:

- Identificação do cliente.
- Validade do contrato.
- Valor contratado.
- Data de vencimento.
- Pagamentos confirmados.
- Pagamentos pendentes.
- Saldo atualizado.
- Existência de contestação.

Nunca cobrar valores já quitados ou sem confirmação suficiente.

### 7. Processamento do agente

O agente analisa os registros financeiros e identifica cobranças elegíveis.

A prioridade é definida pelo tempo de atraso:

| Atraso | Prioridade |
|---|---|
| Até 7 dias | Baixa |
| 8 a 15 dias | Média |
| 16 a 30 dias | Alta |
| Acima de 30 dias | Revisão humana |

A inteligência artificial auxilia na seleção da abordagem comunicacional.

Os valores financeiros e as datas são determinados pelas regras do sistema, não pela inteligência artificial.

### 8. Aprovação de cobranças

O responsável autorizado deverá verificar:

- Identidade do destinatário.
- Saldo atualizado.
- Data de vencimento.
- Conteúdo da mensagem.
- Elegibilidade da cobrança.
- Adequação da abordagem.

Uma aprovação não representa autorização irrestrita para envio. As condições financeiras e de contato devem ser verificadas novamente antes de qualquer comunicação.

### 9. Política de contato

A política interna configurada estabelece:

- Contatos de segunda a sexta-feira.
- Horário operacional entre 9h e 17h.
- Intervalo mínimo de 10 dias entre contatos.
- Limite de dois contatos em 30 dias.
- Comunicação respeitosa e profissional.
- Preservação da privacidade do cliente.

Esses limites representam regras internas do sistema e não uma declaração de conformidade jurídica universal.

Feriados e demais restrições aplicáveis devem ser verificados pelo responsável.

### 10. Cobranças bloqueadas

Não realizar cobranças quando houver:

- Cliente bloqueado ou inativo.
- Contrato inválido.
- Parcela cancelada ou contestada.
- Pagamento pendente de confirmação.
- Saldo inexistente.
- Contato não verificado.
- Impedimento operacional ou de segurança.

Nunca contornar manualmente um bloqueio sem análise e autorização adequada.

### 11. Automação

A rotina de automação pode ser executada pelo responsável técnico autorizado:

`python .\automacao.py`

A rotina contempla backup, análise financeira, verificação de conformidade, preparação de cobranças e geração de relatórios.

A versão atual não realiza envio automático de mensagens reais.

### 12. Relatórios

Os relatórios devem ser utilizados para acompanhamento dos seguintes indicadores:

- Total contratado.
- Total recebido.
- Saldo em aberto.
- Valores vencidos.
- Valores a vencer.
- Pagamentos pendentes.
- Cobranças elegíveis e bloqueadas.

Compartilhar somente relatórios adequados à finalidade e ao nível de acesso do destinatário.

### 13. Proteção das informações

- Não compartilhar credenciais.
- Não copiar o banco para dispositivos não autorizados.
- Não enviar backups por canais inseguros.
- Não divulgar dados de clientes.
- Não alterar arquivos internos manualmente.
- Não excluir chaves ou registros de instalação.
- Não utilizar ferramentas externas de IA com informações confidenciais dos clientes.

### 14. Tratamento de incidentes

Em caso de erro, suspeita de acesso indevido ou perda de informações:

1. Interromper as operações.
2. Fechar o dashboard.
3. Interromper as automações.
4. Preservar os arquivos existentes.
5. Comunicar o responsável técnico.
6. Consultar o manual de recuperação.

Não reinstalar o sistema nem gerar uma nova chave mestra por conta própria.

### 15. Encerramento

Encerrar a sessão no dashboard.

Para interromper o servidor Streamlit, utilizar Ctrl+C no terminal.

### 16. Limites da versão

Esta versão foi homologada em ambiente local e permanece em modo de simulação de comunicações.

A utilização com clientes reais depende de autorização do escritório, revisão jurídica, validação dos canais de comunicação e avaliação das condições de segurança do ambiente.

### 17. Responsável pelo desenvolvimento

Daniel Santiago.

