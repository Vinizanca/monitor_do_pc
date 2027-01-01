# Plano de trabalho compartilhado

Este documento contém propostas e tarefas ainda não executadas. A auditoria de referência está em [RELATORIO_TECNICO.md](RELATORIO_TECNICO.md).

## Regras da equipe

- Bob: arquitetura, análise, planejamento, revisão e testes automatizáveis.
- Claude: revisão independente, sugestões e implementação conforme tarefa acordada.
- Responsável pelo projeto: decisões de produto e testes no Windows/hardware real.
- Nenhum agente deve considerar uma sugestão como autorização para alterar outras áreas do projeto.
- Implementações devem ocorrer em branches separadas e chegar a `main` por revisão/PR.
- Ao concluir, registrar PR/commit, arquivos afetados, testes executados e resultado.

## Backlog priorizado

| ID | Prioridade | Tarefa | Status |
|---|---|---|---|
| P-001 | P0 | Remover dados pessoais do arquivo versionado e revisar histórico/artefatos | PENDENTE |
| P-002 | P0 | Definir política de branches, revisão e proteção de `main` | PENDENTE |
| P-003 | P0 | Criar estrutura inicial de testes e testes unitários para funções puras | PENDENTE |
| P-004 | P1 | Mapear dependências, imports e componentes do runtime | PENDENTE |
| P-005 | P1 | Criar modelos de dados estáveis para as medições | PENDENTE |
| P-006 | P1 | Extrair serviço central de monitoramento sem alterar a UI atual | PENDENTE |
| P-007 | P1 | Padronizar encerramento de threads e processos auxiliares | PENDENTE |
| P-008 | P1 | Reforçar integridade, troca e rollback do atualizador | PENDENTE |
| P-009 | P1 | Testar instalação, atualização, desinstalação e permissões | PENDENTE |
| P-010 | P1 | Criar protótipo independente de UI em PySide6 | PENDENTE |
| P-011 | P1 | Comparar opções de empacotamento e tamanho do instalador PySide6 | PENDENTE |
| P-012 | P2 | Migrar cartões e navegação para a nova interface | PENDENTE |
| P-013 | P2 | Migrar gráficos, histórico, partidas e configurações | PENDENTE |
| P-014 | P2 | Migrar overlay e revisar comportamento em jogos | PENDENTE |
| P-015 | P2 | Revisar segurança e experiência da limpeza de arquivos | PENDENTE |
| P-016 | P2 | Revisar textos de privacidade e consentimento após mudanças | PENDENTE |
| P-017 | P2 | Criar matriz de testes Windows 10/11 e hardware variado | PENDENTE |
| P-018 | P3 | Preparar documentação de usuário, desenvolvimento e release | PENDENTE |

## Plano por fases

### Fase 0 — Segurança e governança
- [ ] P-001 — tratar os dados pessoais do repositório.
- [ ] P-002 — acordar branches, PRs e proteção de `main`.
- [ ] Definir convenção de commits, revisão e versionamento.
- **Critério de saída:** informações privadas não estão no código público nem nos novos artefatos; fluxo de revisão combinado.

### Fase 1 — Base de testes e inventário técnico
- [ ] P-003 — criar testes automatizados iniciais.
- [ ] P-004 — mapear dependências e imports.
- [ ] Testar funções puras: cálculo de FPS mínimo, agregação de histórico, conversão de dados e regras de alertas.
- [ ] Preparar dados simulados para testes sem hardware real.
- **Critério de saída:** testes rodam localmente e no CI sem exigir GPU ou sensores físicos.

### Fase 2 — Desacoplamento do motor
- [ ] P-005 — definir modelos de dados.
- [ ] P-006 — extrair serviço de monitoramento.
- [ ] P-007 — padronizar ciclo de vida de threads e subprocessos.
- [ ] Preservar a UI Tkinter enquanto o serviço é validado.
- **Critério de saída:** a versão atual continua funcionando e a coleta pode ser testada sem abrir a interface.

### Fase 3 — Protótipo PySide6
- [ ] P-010 — criar janela e navegação inicial.
- [ ] Exibir cartões de CPU, GPU, RAM e FPS com dados simulados e depois dados reais.
- [ ] Testar sinais Qt, thread visual e atualização de dados.
- [ ] Medir uso de CPU/RAM em repouso e em atualização.
- [ ] P-011 — comparar empacotadores e tamanho final.
- **Critério de saída:** protótipo estável e instalável em Windows limpo; sem substituir a versão principal ainda.

### Fase 4 — Migração gradual de funcionalidades
- [ ] P-012 — cartões e navegação.
- [ ] P-013 — gráficos, histórico, partidas e configurações.
- [ ] P-014 — overlay.
- [ ] P-015 — limpeza e localização.
- **Critério de saída:** cada tela substituída tem equivalência funcional e testes próprios.

### Fase 5 — Atualizador, instalador e lançamento
- [ ] P-008 — integridade e rollback do atualizador.
- [ ] P-009 — matriz de instalação e remoção.
- [ ] P-016 — atualizar privacidade e consentimento.
- [ ] P-017 — executar matriz Windows 10/11.
- [ ] P-018 — documentação e release.
- **Critério de saída:** build reproduzível, instalação/atualização/remoção validadas, sem regressões críticas conhecidas.

## Matriz inicial de validação

| Área | Cenários obrigatórios |
|---|---|
| Coleta | sensor ausente, contador indisponível, muitos processos, suspensão/retorno |
| FPS | PresentMon ausente, sem permissão, jogo abre/fecha, alt-tab |
| Temperaturas | Libre ausente, sensor ausente, serviço local indisponível |
| Histórico | CSV antigo, ZIP corrompido, falta de permissão, interrupção durante compactação |
| Overlay | hotkey ocupada, múltiplos monitores, DPI, jogo em tela cheia |
| Limpeza | arquivos recentes, arquivo em uso, links/junções, pasta protegida |
| Instalador | cancelamento UAC, falha de download, falha parcial, reinstalação |
| Atualizador | sem internet, pacote incompleto, falha de cópia, rollback |
| UI | janela minimizada, atualização contínua, resize, encerramento durante tarefa |

## Registro de decisões e execução

Adicione abaixo as decisões acordadas, observações do Claude e evidências das tarefas concluídas. Não apague o histórico de decisões; atualize o status do backlog e registre o que foi validado.

### Decisões pendentes
- [ ] Aprovar o fluxo de branches/PRs.
- [ ] Escolher o empacotador após protótipo.
- [ ] Definir quais versões mínimas do Windows serão suportadas na release final.

### Registro de execução
Ainda não há tarefas de implementação concluídas nesta rodada. A criação desta documentação não significa que as tarefas do backlog foram executadas.

- 01/01/2027 (Claude): avaliação da `main` em `c0c31d3` e registro das entregas de limpeza em `relatorios/` (`2027-01-01-avaliacao-claude.md`, `2026-12-31-limpeza-e-otimizacao.md`). Somente documentação; nenhum item do backlog foi marcado como concluído.
