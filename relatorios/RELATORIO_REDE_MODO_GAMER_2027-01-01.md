# Rede, Modo Gamer e integração com o Monitor do PC

**1º de janeiro de 2027 · MonitorPC 1.7 · Windows 11 Enterprise LTSC x64, compilação 26100**

## Resultado

A instalação local recebeu o driver Realtek atualizado, a automação de rede durante jogos e a aba **Otimização**. O limite automático foi aplicado, restaurado e reaplicado em teste. O QoS do roteador voltou à configuração original. O modem permaneceu inalterado.

O download chegou a 598 Mbps em um teste posterior, próximo dos 600 Mbps contratados. Persistiram falhas nas respostas de ping durante transferências. Ainda falta medir a latência dentro dos jogos e confirmar o efeito da automação com uma atualização do Windows em andamento.

Este documento registra intervenções em um computador. O código instalado, a tarefa do Windows e os backups locais não acompanham esta publicação.

## 1. Diagnóstico inicial

- Plano informado de 600 Mbps nos dois sentidos. O upload não foi medido.
- Conexão por cabo a 1 Gbps, placa MSI A520M-A PRO com Realtek RTL8111H. O caminho observado foi PC → Mercusys MR80X → modem da Claro → operadora. Dois saltos privados são compatíveis com roteamento em cascata. A configuração de NAT do modem não foi confirmada.
- Ping inicial médio de 0,35 ms até o roteador, 21,3 ms até a Cloudflare e 29,5 ms até o Google. Respostas recebidas de 20/20, 20/20 e 19/20, respectivamente.
- Quatro transferências individuais ficaram entre 281 e 369 Mbps. A média calculada a partir das taxas em bytes por segundo foi de aproximadamente 325 Mbps.
- A placa já registrava 18.248 descartes de recepção acumulados e nenhum erro de pacote informado. Os testes seguintes usaram diferenças entre contadores, sem atribuir o acumulado a uma única transferência.

### Segurança observada

O perfil Ethernet era público. O firewall estava ativo nos três perfis e bloqueava entradas por padrão. O Defender estava ativo, com proteção em tempo real e assinaturas atualizadas. Registro Remoto e Serviços de Área de Trabalho Remota estavam parados. O cliente SMB exigia assinatura e recusava logon de convidado inseguro.

O servidor HTTP do LibreHardwareMonitor respondeu localmente na porta 8085 sem autenticação. A exposição à rede externa não foi verificada. Antes de restringir o serviço, verificar a dependência do MonitorPC e se o acesso pode ficar limitado ao computador. A inspeção foi pontual e não certifica a segurança integral da rede.

## 2. Ethernet e troca de driver

| Etapa | Download observado | Decisão |
|---|---:|---|
| Quatro fluxos antes dos ajustes | 393 Mbps | Referência inicial |
| Economia de energia desligada | 565 e 663 Mbps | Manter para avaliação |
| Moderação de interrupções desligada | 326 e 442 Mbps | Reativar |
| Moderação restaurada | 540 Mbps | Manter ligada |
| Logo antes da instalação do driver | 193 Mbps | Registrar a variação |
| Primeiro teste válido com o driver novo | 548 Mbps | Confirmar versão ativa |
| Outro servidor após restaurar os ajustes | 477 Mbps | Sem descarte nessa transferência |

Foram desativados EEE, Ethernet Verde, Gigabit Lite e Power Saving Mode. A negociação continuou em 1 Gbps. O RSS permaneceu ativo com quatro filas, o ajuste de janela TCP em normal e o buffer de recepção em 512, máximo informado pelo driver anterior. Desligar a economia de energia pode aumentar o consumo.

O Windows Update não ofereceu outro pacote Realtek na consulta. Foi usado o [pacote oficial da MSI](https://download.msi.com/dvr_exe/mb/realtek_pcielan_w11.zip), com correspondência no INF para o dispositivo 8168, revisão 15. A assinatura do catálogo e a do instalador foram validadas. O pacote anterior foi exportado pelo PnPUtil e o ZIP conferido antes da instalação administrativa.

- Versão anterior 10.39.212.2020, de 12/02/2020.
- Versão instalada e confirmada 10.79.50.1003, de 03/10/2025.
- A instalação reativou três opções de economia de energia. Elas foram desativadas novamente. Não foi necessário reiniciar o PC.

As medições variaram com servidor, horário, carga e número de fluxos. O pico acima do plano e as diferenças entre rodadas não demonstram ganho permanente. Transferências recusadas pelo servidor, inclusive HTTP 429, foram excluídas.

## 3. Roteador e modem

O Mercusys estava com QoS desligado e campos de 1.000 Mbps. Foram testados 570 Mbps nos dois sentidos e prioridade para o PC. Os testes usaram dois downloads simultâneos e ping externo à Cloudflare.

| Cenário | Download | Ping médio sob carga | Respostas ausentes |
|---|---:|---:|---:|
| Antes do QoS | 276 Mbps | 25,3 ms | 6/134 |
| QoS, primeira rodada | 357 Mbps | 33,9 ms | 8/91 |
| QoS, segunda rodada | 432 Mbps | 64,4 ms | 9/65 |
| QoS desligado novamente | 558 Mbps | 30,3 ms | 5/54 |
| Limite de 20 MiB/s por fluxo | 307 Mbps | 23,2 ms | 4/126 |

O QoS não mostrou benefício consistente. A prioridade foi removida, os campos voltaram a 1.000 Mbps e o QoS foi desligado. O painel confirmou a gravação. O limite por fluxo terminou com o teste.

O painel do modem apresentou um certificado não reconhecido. Com autorização para esse endereço local, foi aberta a tela de login. Sem credenciais, não foi possível conferir sinal, modo bridge, NAT ou configurações internas. Nenhum reset foi feito. Em uma transferência estimada em 598 Mbps, o modem respondeu a 52/52 pings, com média de 3,25 ms. A Cloudflare respondeu a 47/52, com média de 32,3 ms. A comparação não localiza sozinha a causa das falhas.

## 4. Testes de limite no computador

A tabela mostra tráfego total da interface, média dos pings respondidos e número de respostas recebidas sobre tentativas. Cada transferência usou um arquivo de teste da Microsoft. Os limites valeram somente para o processo de download.

| Condição | Taxa | Cloudflare | Google | Roteador | Descartes da placa |
|---|---:|---:|---:|---:|---:|
| Repouso | 0 Mbps | 21,2 ms · 44/44 | 25,6 ms · 44/44 | 44/44 | 0 |
| Sem limite | 415 Mbps | 25,4 ms · 35/35 | 32,1 ms · 33/35 | 33/35 | 5.505 |
| 30 MiB/s | 248 Mbps | 22,4 ms · 64/67 | 26,8 ms · 64/67 | 67/67 | 352 |
| 15 MiB/s | 127 Mbps | 21,1 ms · 126/129 | 26,2 ms · 127/129 | 129/129 | 0 |
| Sem limite, repetição | 483 Mbps | 24,7 ms · 33/34 | 28,8 ms · 32/34 | 34/34 | 2.125 |

Com 15 MiB/s, o ping médio ficou próximo do repouso, com redução expressiva da vazão. Mesmo sem descartes locais nessa rodada, faltaram respostas externas. As janelas tinham durações diferentes. Descartes da placa, ausência de resposta ICMP e perda de pacotes de uma partida são indicadores distintos.

## 5. Modo Gamer automático

A tarefa local **ModoGamerRede** inicia com o Windows, roda como SYSTEM e consulta os processos a cada 10 segundos. A preferência do usuário fica em HKCU, em Software\ModoGamerRede, valor Auto. A tarefa registra Active e Status na chave correspondente de HKLM. A preferência é individual, mas o controle de banda afeta a Otimização de Entrega do computador.

Com a preferência ligada e um processo compatível em execução, a tarefa aplica 10% aos downloads em segundo plano da Otimização de Entrega quando encontra o padrão de 45%. Ao desligar ou sair dos jogos, restaura o padrão se a alteração ainda for a aplicada pela tarefa. O percentual usa a banda disponível estimada pelo Windows. Não há limite fixo geral de 60 Mbps.

- Jogos reconhecidos por nome de processo incluem Roblox, CS2, Fortnite, GTA V, EA Sports FC 26, PC Fish e Rob Run.
- Steam, Epic, navegadores e demais transferências independentes permanecem fora desse limite.
- O atalho **Modo Gamer - Rede** alterna a preferência. A tarefa funciona com o MonitorPC fechado.
- Teste com Roblox aberto confirmou 10%, retorno a 45% ao desligar e nova aplicação de 10% pelo atalho. A saída natural do jogo e a inicialização após reiniciar o Windows ainda precisam de teste específico.
- Os 10% são uma escolha inicial. Os ensaios com limites no processo de download não validam esse percentual para atualizações reais.

## 6. MonitorPC 1.7

| Local | Implementação |
|---|---|
| Configurações → Partidas | Controle automático e estado da tarefa em relatorio.py |
| Menu principal | Aba Otimização entre Aparência e Configurações, com ícone de vassoura em desenho.py e navegação em aparencia.py |
| Otimização | Arquivos temporários, Iniciar com o Windows e Sistema, antes em Configurações |
| Otimização → Jogo e rede | Reutiliza o controle de Partidas em janela_limpeza.py, lista jogos e oferece acesso ao Modo de Jogo do Windows |

A tela consulta o estado em intervalos de dois segundos enquanto visível. O atalho para o Modo de Jogo abre as configurações nativas. Não foi alterada a preferência nativa. Foram testadas a montagem das telas em Tk, a alternância da preferência em Partidas e a abertura da seção Jogo e rede em janela oculta. O processo do aplicativo foi reaberto e respondeu após a instalação. Nenhuma limpeza foi executada.

## 7. Recuperação e próximos passos

1. Para suspender o modo automático, desmarcar a opção em Jogo e rede e aguardar um ciclo. Conferir o retorno ao padrão antes de remover a tarefa. Se a tarefa parar inesperadamente ou houver alteração manual da política, conferir o valor efetivo no Windows.
2. Preservar os backups locais do driver e dos módulos. Os arquivos foram gerados em etapas diferentes. O backup anterior à aba Otimização contém aparencia.py e desenho.py. O backup anterior a Jogo e rede corresponde a janela_limpeza.py. O original de relatorio.py antecede o controle em Partidas.
3. Integrar os módulos ao código-fonte versionado e revisar instalação, atualização, permissões e desinstalação da tarefa antes de distribuir. Uma atualização pode substituir os arquivos locais. Instalar somente as telas em outro PC não cria a automação.
4. Comparar partidas no mesmo servidor, com e sem atualização em segundo plano, medindo latência, variação e perda informada pelo jogo. Repetir em horários diferentes e registrar o volume transferido. Se o problema persistir, pedir à operadora uma verificação do sinal e dos erros do enlace.

Os resultados refletem os testes desta sessão. Foram omitidos credenciais, identificadores individuais e endereços da rede local.
