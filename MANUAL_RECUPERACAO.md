# Manual de Backup e Recuperação
## Agente de Cobrança Jurídica — Versão 1.0.0

### 1. Objetivo

Estabelecer procedimentos para preservação, validação e recuperação das informações do sistema.

### 2. Estrutura de armazenamento

| Local | Finalidade |
|---|---|
| dados/ | Banco operacional |
| backups/ | Backups criptografados |
| recuperacao/ | Arquivos históricos protegidos |
| logs/ | Registros operacionais |
| LOCALAPPDATA | Chave mestra e registros de segurança |

O banco operacional é denominado escritorio.db.

Os backups protegidos utilizam a extensão .enc.

Os arquivos de recuperação da chave utilizam a extensão .rec.

### 3. Criptografia

O banco operacional utiliza criptografia dos campos pessoais e das mensagens de cobrança.

Os backups possuem criptografia integral.

A chave mestra é protegida pela DPAPI do Windows.

A perda da chave mestra e de todas as cópias de recuperação poderá tornar os dados permanentemente inacessíveis.

### 4. Criação de backup

O responsável técnico poderá executar:

`python .\backup.py`

A rotina de automação também contempla a criação de backup.

Conferir os arquivos existentes:

`Get-ChildItem .\backups -Filter *.enc`

Manter cópias protegidas em armazenamento independente do computador principal.

A existência de um arquivo não garante sua integridade. A recuperação deve ser validada periodicamente.

### 5. Diagnóstico de segurança

Executar:

`python .\diagnostico_seguranca.py`

Em seguida:

`python .\seguranca_operacional.py`

O resultado operacional esperado é:

- Sistema operacional: SIM
- Diagnóstico: SISTEMA_OPERACIONAL

Caso exista bloqueio, não tentar contornar os mecanismos de segurança.

### 6. Simulação de recuperação

Selecionar um backup operacional protegido e compatível com a versão atual.

Executar:

`python .\recuperar_banco.py --backup ".\backups\NOME_DO_BACKUP.enc"`

Substituir NOME_DO_BACKUP.enc pelo nome real do arquivo.

Resultado esperado:

- Backup validado: OK
- Campos protegidos: OK
- Modo: SIMULACAO
- Nenhum banco foi alterado.

A simulação deverá preceder qualquer recuperação definitiva.

### 7. Recuperação após perda do banco

Procedimento exclusivo do responsável técnico autorizado.

Pré-requisitos:

- Dashboard fechado.
- Automações interrompidas.
- Sincronização do OneDrive pausada.
- Ausência de outros processos utilizando o banco.
- Chave mestra disponível.
- Registros de instalação preservados.
- Backup operacional validado.
- Autorização expressa do responsável.

Executar:

`python .\recuperar_banco.py --backup ".\backups\NOME_DO_BACKUP.enc" --executar`

Quando solicitado, confirmar digitando:

RECUPERAR

O resultado esperado é RECUPERACAO_CONCLUIDA.

O procedimento não deve sobrescrever um banco existente.

### 8. Banco existente, porém corrompido

Não excluir o banco imediatamente.

Preservar o arquivo para análise técnica.

Não executar nova instalação, migração ou geração de chave.

A remoção ou transferência controlada do banco corrompido exige avaliação e autorização específicas.

Somente depois dessa análise poderá ser aplicado o procedimento de recuperação.

### 9. Validação após recuperação

Executar:

`python .\seguranca_operacional.py`

Conferir no dashboard:

- Clientes.
- Contratos.
- Parcelas.
- Pagamentos.
- Saldos financeiros.
- Cobranças.
- Usuários.
- Auditoria.

Comparar os resultados com os registros disponíveis da data do backup.

Pagamentos e alterações posteriores ao backup poderão precisar de reconciliação.

### 10. Teste controlado de substituição

Executar:

`python .\testar_substituicao.py`

O teste utiliza um ambiente temporário e verifica a substituição controlada, preservando o banco principal e o backup original.

Resultado esperado:

TESTE DE SUBSTITUICAO APROVADO

### 11. Recuperação da chave mestra

Utilizar exclusivamente uma cópia de recuperação confiável.

A recuperação depende da senha correspondente e da identidade SHA-256 previamente verificada.

O responsável técnico deverá consultar as instruções do módulo restaurar_chave.py.

Nunca gerar uma nova chave para tentar acessar dados criptografados com a chave anterior.

Nunca registrar a senha de recuperação neste manual.

### 12. Arquivos históricos

Durante a homologação, 13 arquivos históricos foram protegidos integralmente e validados byte a byte.

Os arquivos originais foram excluídos mediante autorização e verificação das respectivas cópias criptografadas.

Backups legados não são diretamente compatíveis com a recuperação operacional da versão atual.

Sua utilização exige procedimento técnico específico.

### 13. Armazenamento externo

Manter cópias de recuperação e backups em locais autorizados e protegidos.

Verificar a integridade dos arquivos após transferências.

Armazenar a senha de recuperação separadamente dos arquivos protegidos.

A sincronização em nuvem não substitui uma estratégia independente de backup.

Versões históricas e arquivos excluídos existentes na nuvem devem ser avaliados conforme as políticas de retenção e privacidade do escritório.

### 14. Periodicidade recomendada

| Atividade | Frequência |
|---|---|
| Diagnóstico operacional | Diariamente |
| Backup | Diariamente e antes de alterações relevantes |
| Validação de backup | Semanalmente |
| Teste controlado de recuperação | Mensalmente |
| Revisão de acessos | Mensalmente |
| Revisão da estratégia de recuperação | Trimestralmente |

### 15. Procedimentos proibidos

- Excluir a chave mestra.
- Sobrescrever o banco sem autorização.
- Restaurar backups não validados.
- Desativar a criptografia.
- Contornar bloqueios de segurança.
- Compartilhar senhas de recuperação.
- Executar uma nova instalação sobre um ambiente existente.
- Armazenar cópias desprotegidas do banco.

### 16. Evidências de homologação

- 1.047 testes automatizados aprovados.
- Nenhuma falha ou erro na suíte geral.
- Migração criptográfica concluída.
- Backup operacional validado.
- Recuperação integrada em ambiente temporário aprovada.
- Substituição controlada aprovada.
- Banco principal preservado.
- Limpeza controlada dos arquivos históricos concluída.

### 17. Limitações

A recuperação após perda isolada do banco foi validada em ambiente temporário.

A recuperação completa após perda do computador ainda não foi homologada.

A exclusão de arquivos não representa apagamento seguro dos dispositivos físicos.

A proteção do sistema depende também da segurança do Windows, das permissões de acesso, da proteção das credenciais e das políticas do escritório.

### 18. Responsável pelo desenvolvimento

Daniel Santiago.

