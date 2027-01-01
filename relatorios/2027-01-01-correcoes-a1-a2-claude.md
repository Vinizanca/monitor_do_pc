# Correções A-1 e A-2 (Claude) — 01/01/2027

Base: `33b190c`. Refere-se à avaliação completa (PR #21).

## A-1: LibreHardwareMonitor e script de administrador
- O ZIP é copiado para Program Files, conferido por SHA-256 e só então extraído.
- O PowerShell elevado lê o script uma vez, confere o SHA-256 e executa o que está na memória; é chamado pelo caminho completo.
- Vale para instalações feitas com um instalador gerado depois desta mudança. Instalações existentes não mudam.

## A-2: retorno à versão anterior
- A cópia anterior só é apagada depois que a versão nova confirma que abriu.
- Se fechar sem confirmar, a anterior é restaurada e reaberta, e o aviso automático não insiste naquela revisão.
- Se continuar aberta sem confirmar por 3 minutos, nada é alterado e a cópia fica guardada.
- O CI passa a abrir o pacote no Python reduzido do instalador antes da publicação.

## Limitações
- O auxiliar que aplica a atualização é o **já instalado**: a volta automática só vale a partir da atualização seguinte a esta.
- Não cobre uma versão que abre e apresenta erro depois.
- Não testado em PC real: pedido de administrador, instalação do Libre e atualização de ponta a ponta.
