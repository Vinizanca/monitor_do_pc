# Revisão técnica — atualizador e instalador

**Branch:** `audit/updater-installer-safety`  
**Base:** `main`  
**Escopo:** leitura estática de `1_janela_principal/atualizar.py` e `6_instalador/motor.py`.  
**Limitação:** não foram executados no Windows, em VM ou em hardware real. Os itens abaixo são achados de código e riscos a validar; não representam testes de instalação.

## Resumo executivo

A instalação e atualização precisam de garantias mais fortes antes de serem consideradas seguras para distribuição. Há riscos de efeitos colaterais durante o ensaio do atualizador, de instalação parcial e de remoção de recursos preexistentes do Windows.

Nenhum código funcional foi alterado nesta revisão. O objetivo deste documento é orientar correções pequenas, testáveis e revisáveis.

## Achados

### A-001 — O ensaio do atualizador executa scripts, não apenas os valida

**Arquivo:** `1_janela_principal/atualizar.py`  
**Trechos:** constante `ENSAIO` e função `instalar()`.

O ensaio percorre os arquivos `*.py*` do diretório temporário e chama `runpy.run_path(..., run_name='ensaio')`. Isso executa o código de nível superior de cada script. Portanto, não é uma validação estática de sintaxe/imports: pode disparar inicializações, operações de arquivo, processos ou outras ações caso algum módulo tenha efeitos colaterais no escopo global.

**Risco:** uma atualização pode executar lógica de aplicação durante a etapa apresentada como teste. O processo também não equivale a uma suíte automatizada nem comprova compatibilidade funcional.

**Correção proposta:**
1. Substituir a execução indiscriminada por validação de sintaxe com `compileall` ou `ast.parse`.
2. Criar testes unitários em processo isolado para módulos sem dependência de hardware/UI.
3. Se for necessário validar imports, fazê-lo em ambiente temporário com lista explícita de módulos seguros e sem executar entrypoints.
4. Manter os arquivos atuais intactos até a validação terminar.

**Prioridade:** alta.

### A-002 — O atualizador achata os caminhos dos arquivos do ZIP

**Arquivo:** `1_janela_principal/atualizar.py`  
**Trecho:** `arquivos_do_zip()`.

O código captura o nome do arquivo dentro das pastas `1-6` e guarda o conteúdo em um dicionário usando apenas o basename (`novos[achado.group(1)]`). A estrutura de diretórios é descartada. Se houver dois scripts com o mesmo nome em pastas diferentes, um conteúdo sobrescreve o outro silenciosamente. O formato atual também pressupõe que todos os scripts necessários possam ser instalados juntos em uma única pasta.

**Risco:** colisão de nomes e pacote incompleto ou diferente da estrutura real esperada pela aplicação.

**Correção proposta:**
1. Preservar caminhos relativos no pacote e validar cada caminho contra traversal.
2. Definir explicitamente a estrutura de destino da aplicação.
3. Rejeitar colisões e caminhos inesperados, em vez de sobrescrever silenciosamente.
4. Adicionar testes com ZIP contendo basename repetido, caminho inválido, arquivo obrigatório ausente e arquivo extra.

**Prioridade:** alta.

### A-003 — O atualizador não restaura o backup se a cópia de backup falhar parcialmente

**Arquivo:** `1_janela_principal/atualizar.py`  
**Trecho:** função `instalar()`.

O código remove `app_anterior` antes de criar um novo backup e só entra no bloco de restauração depois que `shutil.copytree(pasta, anterior, ...)` termina. Se a criação do backup falhar no meio, a atualização aborta, mas pode deixar um diretório `app_anterior` incompleto e perde o backup anterior que havia sido removido. Os arquivos atuais não começaram a ser substituídos nesse ponto, mas a recuperação anterior fica indisponível.

**Correção proposta:**
1. Criar backup em diretório temporário único.
2. Verificar que o backup foi concluído.
3. Só então promover o backup para o nome de recuperação, preservando o backup anterior até a promoção.
4. Registrar estado e validar rollback em falhas simuladas de cópia.

**Prioridade:** média-alta.

### A-004 — O instalador pode sobrescrever recursos preexistentes do LibreHardwareMonitor

**Arquivo:** `6_instalador/motor.py`  
**Trechos:** `script_admin_instalar()` e `script_admin_remover()`.

A instalação copia arquivos para `PASTA_LIBRE` com `Copy-Item ... -Force`, registra uma tarefa agendada com `Register-ScheduledTask ... -Force` e cria uma regra de firewall apenas se não existir uma regra com o mesmo nome. Na remoção, o script sempre tenta cancelar a tarefa com esse nome, remover a regra com esse nome e apagar a pasta `PASTA_LIBRE`, sem comprovar que esses recursos foram criados por esta instalação.

**Risco:** uma instalação anterior ou configuração independente com os mesmos nomes/caminho pode ser sobrescrita ou removida. Em particular, uma regra que já existia é preservada na instalação, mas pode ser removida na desinstalação.

**Correção proposta:**
1. Antes de alterar cada recurso, registrar se já existia e se foi criado/alterado por esta instalação.
2. Guardar metadados de propriedade/versão em `instalado.json` ou manifesto próprio.
3. Na remoção, apagar somente recursos comprovadamente criados pela instalação atual.
4. Não usar `-Force` sobre recursos preexistentes sem fluxo explícito de backup/consentimento.
5. Testar cenários com tarefa, regra e pasta preexistentes.

**Prioridade:** crítica antes de distribuir instalador.

### A-005 — Instalação principal sem transação/rollback completo

**Arquivo:** `6_instalador/motor.py`  
**Trecho:** função `instalar()`.

A instalação copia runtime e app diretamente para a pasta final usando `copytree(..., dirs_exist_ok=True)`. Em uma atualização/reinstalação, arquivos podem ser sobrescritos antes de todas as etapas e do registro final. Se houver falha posterior, não há restauração integral do conteúdo anterior. Algumas etapas opcionais são tratadas como aviso, mas a cópia principal e o registro final têm caminhos de falha diferentes.

**Risco:** diretório final em estado misto, com arquivos de versões diferentes, especialmente se houver interrupção ou falta de espaço/permissão.

**Correção proposta:**
1. Preparar runtime/app em diretório staging no mesmo volume.
2. Validar os arquivos e o manifesto no staging.
3. Fazer backup da instalação anterior.
4. Promover staging para o destino com estratégia de troca/rollback compatível com Windows.
5. Não remover backup válido até confirmar inicialização da nova versão.
6. Testar interrupção, falta de espaço, arquivo em uso e permissão negada.

**Prioridade:** alta.

## Plano de correção e testes

- [ ] T-001 — Escrever testes para parsing seguro de ZIP e preservação de caminhos.
- [ ] T-002 — Substituir o ensaio com `runpy` por validação sem execução de entrypoints.
- [ ] T-003 — Implementar backup temporário e promoção atômica/recuperável no atualizador.
- [ ] T-004 — Criar manifesto de propriedade dos recursos instalados.
- [ ] T-005 — Fazer a desinstalação remover somente recursos criados por esta instalação.
- [ ] T-006 — Implementar staging e rollback para runtime/app.
- [ ] T-007 — Validar em VM Windows 10 e Windows 11, incluindo falhas induzidas e reinstalação.

## Regras de segurança para a próxima etapa

1. Não executar scripts do pacote recebido para “testá-los”.
2. Não apagar backups válidos antes de criar e verificar o novo backup.
3. Não sobrescrever/remover tarefas, regras de firewall, pastas ou grupos preexistentes sem rastrear propriedade.
4. Não testar instalação/desinstalação em máquina principal antes de validar em VM ou ambiente descartável.
5. Não afirmar que a correção está validada em Windows até executar a matriz de testes correspondente.

## Instruções de revisão para Claude

Claude: leia este documento junto com `testes/README.md`, `testes/RELATORIO_TECNICO.md` e o código citado. Revise especialmente os cenários de recursos preexistentes, falha parcial e rollback. Acrescente comentários/sugestões em uma revisão separada; não altere a branch principal nem faça merge. Diferencie achados confirmados por leitura de hipóteses que exigem execução.
