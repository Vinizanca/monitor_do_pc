# GPU e VRAM dedicada por processo — 01/01/2027

## Implementação

A aba Processos passa a reunir quatro rankings no mesmo painel: CPU, RAM, GPU e VRAM dedicada. Cada quadro tem rolagem independente, é recolhível e permite expandir programas com vários PIDs. As preferências anteriores continuam válidas.

A GPU por processo usa o maior motor gráfico medido pelo Windows, e o ranking por programa agrega os PIDs por motor e usa o maior valor (limite de 100%). A memória dedicada é lida pelo contador PDH GPU Process Memory / Dedicated Usage, agregada por PID e adaptador, em MiB (exibidos como MB). Recursos compartilhados podem aparecer em mais de um processo; a soma do ranking não representa o total físico de VRAM. Referência: https://devblogs.microsoft.com/directx/gpus-in-the-task-manager/

Somente PIDs com amostra válida e identidade compatível entre leituras são exibidos. Uma leitura ausente não é convertida em zero. A consulta ocorre na aba Processos visível, aproximadamente a cada três segundos, sem downloads, PowerShell ou administrador adicional, e sem gravar novas colunas no histórico. Os contadores globais anteriores permanecem independentes.

## Validação

23 testes unitários locais aprovados, incluindo seis novos testes de agregação, dados ausentes, PID reciclado e interface. O teste integrado do Windows em modo demo foi ampliado para verificar os quatro quadros. A leitura real de GPU/VRAM depende do driver e dos contadores WDDM do equipamento e ainda necessita comparação com o Gerenciador de Tarefas, inclusive em GPU integrada e dedicada. O instalador continua de teste, sem assinatura digital; atualizador automático permanece suspenso.
