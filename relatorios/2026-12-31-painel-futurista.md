# Relatório — Painel Futurista original (Bob)

**31/12/2026 · implementação em branch de design**

## Referência e objetivo
Zanca aprovou a imagem `testes/Painel Futurista de Monitoramento do PC.png`. O desenho anterior era uma aproximação e não correspondia à referência. Esta versão usa a disposição visual do mockup, com as medições reais do aplicativo em vez de uma imagem estática.

## Alterações
- Canvas responsivo com cabeçalho, faixa angular, barra lateral clicável, cartões CPU/GPU/RAM, FPS com série e extremos observados, resumo dos processos, sistema, temperaturas, capacidade e atividade de disco.
- Tema Escuro ajustado à referência; Claro, Preto, Oceano, Roxo e Gamer preservam as paletas existentes. A seleção direta mantém a gravação de aparência, personalizações e atualização do balão.
- Monitor, gráficos e processos funcionam no painel. Histórico, aparência, configurações, peças, limpeza, partidas e overlay continuam nas funções existentes. O botão de atualização continua nativo e funcional.
- Indicadores adicionais (rede, ping, VRAM, ventoinha, discos) acessíveis em Gráficos. Listas detalhadas mantêm expansão, rolagem e localização de arquivos.
- Sem novas dependências no aplicativo e sem mudança no motor de coleta, instalador ou mecanismo de atualização.

## Evidências locais
- Compilação Python: aprovada.
- Cinco testes automatizados de desenho/estado: aprovados, incluindo os 6 temas, 4 dimensões, 3 páginas, navegação, listas, dados ausentes e FPS.
- Conferência visual da composição por renderização dos comandos do Canvas com dados de teste. Não equivale a captura Tk real.
- O ambiente Linux não disponibiliza um display Tk utilizável. O teste integrado da janela no GitHub Actions (Windows) passou: seis temas, duas dimensões, três páginas, configurações e animação em modo demo. [Execução 53065969938](https://github.com/Vinizanca/monitor_do_pc/actions/runs/53065969938).

## Limitações e pendências
- O aplicativo usa a moldura nativa do Windows, ícones vetoriais próprios e dados reais. A imagem de referência é um mockup, não se promete igualdade pixel a pixel.
- A temperatura da placa-mãe não é coletada pelo motor atual; mostra indisponível (ou hotspot da GPU com seu próprio rótulo). Processos reais não terão necessariamente os mesmos nomes/ícones da imagem.
- Validar Windows 10/11, sensores reais, consumo, DPI, overlay, atualização e empacotamento antes de declarar entrega estável. O teste Tk em Windows foi aprovado em modo demo; não substitui a validação em hardware real.
