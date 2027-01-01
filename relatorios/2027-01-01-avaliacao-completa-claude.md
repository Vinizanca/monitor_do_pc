# Avaliação do projeto (Claude) — 01/01/2027

Versão avaliada: `33b190c` (`main`).

## Resumo
Os testes passam e o canal de atualização assinado já está publicando. Os pontos mais urgentes são: conferir o Libre antes de copiá-lo como administrador, ter volta automática se uma atualização não abrir e tirar os dados pessoais do repositório público.

## Alta
| # | Problema | Onde | Como arrumar |
|---|---|---|---|
| A-1 | O Libre é conferido por SHA-256 no download, mas depois fica em pasta gravável pelo usuário e é copiado para Program Files **sem nova conferência**; a tarefa o executa com privilégios elevados. O `.ps1` elevado também é gravado no `%TEMP%`. Outro programa na mesma conta poderia trocar esses arquivos (risco visto no código, não reproduzido). | `6_instalador/motor.py`: `obter_libre`, `script_admin_instalar`, `executar_admin` | Fazer como no PawnIO: copiar o ZIP para pasta protegida, conferir o hash e extrair lá. Passar o script sem arquivo alterável ou conferir o hash dele. |
| A-2 | A cópia anterior é apagada logo após iniciar a versão nova. Se ela não abrir, não há volta automática nem como atualizar de novo. Cada mudança de código na `main` é publicada no canal, e os testes não executam o pacote no Python reduzido do instalador. | `canal_atualizacao.py`: `executar_auxiliar`; `.github/workflows/atualizacoes.yml` | A versão nova grava um sinal de "abri"; sem o sinal, restaurar a anterior. Testar o pacote no runtime reduzido antes de assinar. |
| A-3 | Nome e e-mail do responsável continuam versionados no repositório público; a PR #1 segue aberta. O histórico do Git também os guarda. | `6_instalador/dados_do_responsavel.txt` | Usar variáveis do GitHub Actions. Ajustar `gerar_atualizacao.py` junto, pois ele lê esse arquivo (só integrar a PR pode quebrar a publicação). |

## Média
| # | Problema | Onde | Como arrumar |
|---|---|---|---|
| M-1 | Atualizar pelo instalador completo apaga `versao_atualizacao.json`: a versão local volta a 0, o app oferece de novo o pacote publicado (mesmo que seja mais antigo) e perde a proteção contra regressão. | `motor.py`: `atualizar_instalacao` | Embutir a sequência no instalador ou preservar o arquivo. |
| M-2 | Configurações diz "Atualizações pelo aplicativo suspensas por segurança", mas o canal está ativo. A opção `avisar_atualizacao` existe e é ignorada. | `aparencia.py:323`, `atualizar.py` | Corrigir o texto e criar a caixa para ligar/desligar o aviso. |
| M-3 | Não há trava de instância única. Abrir duas vezes faz as duas disputarem o CSV da sessão, o `historico.zip` e a sessão do PresentMon. | `monitor_gui.pyw` | Usar um mutex e, se já existir, mostrar a janela aberta. |
| M-4 | O histórico cresce sem limite e é recompactado inteiro, na linha da interface, ao abrir e ao fechar. Em teste com dados sintéticos: 100 h = 0,9 s; 1000 h = 9,3 s (ZIP de 29 MB). | `4_historico/historico.py` | Um arquivo por mês e compactação em segundo plano. |
| M-5 | Se o `historico.zip` corromper, a compactação passa a falhar sempre e o CSV só cresce. | `compactar_historico` | Renomear o ZIP defeituoso e começar outro. |
| M-6 | Em instalação existente, o instalador não permite adicionar Libre, PawnIO etc. (só o Modo Gamer). | `instalador.pyw` | Mostrar a tela de componentes também na atualização. |
| M-7 | O manifesto vence em 90 dias: sem nova publicação, a consulta passa a dar erro. | `gerar_atualizacao.py` | Agendar nova assinatura periódica. |

## Baixa
- B-1: README cita termos 1.7; o código está em 1.8. `configurar_canal.pyw` tem "1.8" fixo.
- B-2: fora do Windows, a aba Otimização falha (`import winreg` em `relatorio.py`), e o teste do painel não roda mais no Linux.
- B-3: o cartão Temperaturas ainda mostra "Placa Mãe —" sem haver medição.
- B-4: se a atualização falhar, o Monitor não é reaberto.
- B-5: a publicação troca o ZIP antes do manifesto; nesse intervalo a consulta pode falhar.
- B-6: há 21 ramos além da `main` e 6 PRs abertas (3 do Dependabot, #1, #2 e #3).

## Desde a avaliação anterior
- C-01: continua (A-3). C-02 (atualizador suspenso): resolvido, resta o texto (M-2).
- C-04: continua (B-3). C-03 (botões do balão): não reconferido.
- Abas de GPU e memória dedicada: já implementadas.

## Verificações
- Linux, Python 3.13 com Tk: 46 testes, 43 aprovados e 3 pulados (exigem Windows); teste dos termos aprovado.
- `smoke_painel_windows.py` no Linux: falhou (B-2).
- GitHub Actions no commit avaliado: testes em Windows, assinatura e publicação concluídos.
- Não testado: PC Windows real, sensores, FPS, instalação e atualização de ponta a ponta.
