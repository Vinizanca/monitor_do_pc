# Testes, auditoria e planejamento

Esta pasta é o quadro compartilhado de trabalho do Monitor do PC para o responsável pelo projeto, ChatGPT (Bob) e Claude.

## Como usar

- Consulte primeiro [RELATORIO_TECNICO.md](RELATORIO_TECNICO.md) para entender os achados da auditoria.
- Consulte [PLANO_DE_TRABALHO.md](PLANO_DE_TRABALHO.md) para acompanhar prioridades, propostas e critérios de validação.
- Itens planejados permanecem aqui até serem implementados e validados.
- Quando uma tarefa for concluída, registre a evidência e a validação antes de movê-la para concluídas.
- Não marque como concluído algo que apenas foi escrito ou revisado; execução e teste são estados diferentes.

## Convenção de status

- **PENDENTE:** ainda não começou.
- **EM ANÁLISE:** proposta sendo discutida por Bob, Claude ou responsável.
- **EM EXECUÇÃO:** implementação autorizada e em andamento.
- **AGUARDANDO TESTE:** implementação feita, mas falta validação.
- **CONCLUÍDO:** implementado e validado; registrar commit/PR e evidência.
- **BLOQUEADO:** depende de decisão, ambiente ou informação.

## Regra de segurança

Nenhuma alteração funcional deve ser feita apenas porque está listada aqui. Mudanças no código devem ser discutidas, implementadas em branch apropriada, revisadas e testadas antes de integrar em `main`.
