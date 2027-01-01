# Painel Futurista — plano de implementação

**Status: AGUARDANDO TESTE** · 31/12/2026

Referência aprovada por Zanca: [Painel Futurista de Monitoramento do PC.png](Painel%20Futurista%20de%20Monitoramento%20do%20PC.png). Substitui a proposta visual anterior (PR #4). A referência é um mockup, não uma captura de sensores.

## Escopo
- Reproduzir o layout do mockup no Canvas Tkinter: navegação lateral funcional; boas-vindas; CPU, GPU, RAM; FPS com série real; processos; sistema, temperaturas, disco; seis seletores de tema.
- Preservar dados, coleta, overlay, localização, limpeza, histórico, atualização e configurações. Sem nova dependência. Manter a moldura nativa do Windows para acessibilidade e controles da janela.
- Usar medições reais; dados indisponíveis devem aparecer como —. Diferenciar espaço em disco de atividade. Exibir 1% low corretamente; mínimo/máximo observados da sessão não equivalem a 1% low.
- Manter demais temas e personalizações; aproximar a paleta Escuro do mockup. Preservar métricas adicionais em gráficos e processos detalhados.

## Critérios de validação
- Compilação Python; teste do Canvas e modo demo, redimensionamento, navegação, temas, visibilidade e sensores ausentes.
- Revisão em PR e teste em Windows 10/11/hardware real (incluindo atualização). Não declarar fidelidade pixel a pixel nem validação Windows sem evidência.
- Itens ainda não validados permanecem em testes, conforme o fluxo de trabalho do projeto.

## Evidências
- Compilação e cinco testes locais aprovados; conferência visual de composição com Canvas simulado.
- GitHub Actions Windows: compilação, cinco testes e janela Tk em modo demo aprovados ([execução 53065969938](https://github.com/Vinizanca/monitor_do_pc/actions/runs/53065969938)). Pendente: verificação por Claude e teste em hardware real. Relatório: [relatorios/2026-12-31-painel-futurista.md](../relatorios/2026-12-31-painel-futurista.md).
