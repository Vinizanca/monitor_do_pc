# Correções M-1 a M-7 (itens 4 a 10)

Data: 01/01/2027. Base: ramo da correção de A-1 e A-2 (PR #22).

| Item | O que mudou |
|---|---|
| M-1 | A atualização pelo instalador mantém `app/versao_atualizacao.json`. |
| M-2 | Configurações ganhou a opção "Avisar ao abrir quando houver atualização", agora respeitada. |
| M-3 | Uma segunda cópia traz a primeira para a frente e sai (código 3, que não desfaz atualização). |
| M-4 | Acima de 10 MB, `historico.zip` é guardado como `historico_arquivo_*.zip`; os gráficos leem todos. |
| M-5 | ZIP com defeito é renomeado para `historico_danificado_*.zip` e a gravação continua. Arquivo apenas em uso não é renomeado. |
| M-6 | Depois de atualizar, o instalador oferece os componentes que faltam ou falharam. |
| M-7 | Fluxo mensal renova só a validade do manifesto, depois de conferir a assinatura atual. |

O desinstalador, ao manter o histórico, mantém também os arquivos arquivados e danificados.

## Limites
- Não testado em um Windows real: UAC, instalação dos componentes, trazer a janela para a frente e a renovação (o fluxo só roda na `main`).
- Os termos citam apenas `historico.zip`; o texto não foi alterado para não exigir novo aceite.
- Voltar a uma versão antiga do Monitor faz os gráficos ignorarem os arquivos `historico_arquivo_*.zip` (eles continuam no disco).
- O GitHub desativa agendamentos após 60 dias sem atividade no repositório.
- Quem já tem componente que falhou em uma instalação antiga, sem registro da falha, não o vê na lista (exceto PawnIO).
