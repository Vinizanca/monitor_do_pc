# Relatório geral consolidado — Monitor do PC

- **Data de consolidação:** 31/12/2026
- **Repositório:** `Vinizanca/monitor_do_pc`
- **Relatórios reunidos:** auditoria técnica inicial + revisão do atualizador e instalador
- **Escopo:** análise estática de código, arquitetura, segurança operacional e planejamento.
- **Execução em Windows/VM:** não realizada nesta etapa.

## 1. Resumo do trabalho realizado

1. Revisão estática da estrutura do projeto e dos módulos de interface, medições, FPS, histórico, overlay, limpeza, localização, instalador, atualização e empacotamento.
2. Identificação de riscos de privacidade, compatibilidade Windows, encerramento de threads/processos, integridade do histórico, atualização, instalação e desinstalação.
3. Registro do plano de trabalho compartilhado para Bob, Claude e responsável pelo projeto.
4. Preparação de uma correção isolada para neutralizar dados pessoais no arquivo versionado do instalador.
5. Revisão específica do atualizador e do motor de instalação, com cinco achados adicionais e sete tarefas de correção/teste.
6. Definição de direção visual para a nova interface: referência escura com detalhes roxos, cartões de CPU/GPU/RAM, navegação lateral e indicadores em tempo real. A tecnologia indicada para protótipo é PySide6, com migração gradual.

## 2. Estado das alterações no GitHub

| Item | Estado | Observação |
|---|---|---|
| PR #1 — neutralizar dados pessoais | Aberto, draft, sem merge | Alteração limitada a `6_instalador/dados_do_responsavel.txt`; valores substituídos por `PREENCHER`. |
| PR #2 — auditoria do atualizador/instalador | Aberto, draft, sem merge | Adiciona documentação; nenhum código funcional alterado. |
| Auditoria técnica inicial | Documentada | `testes/RELATORIO_TECNICO.md`. |
| Plano de trabalho | Documentado | `testes/PLANO_DE_TRABALHO.md`. |
| Revisão atualizador/instalador | Documentada | `testes/REVISAO_ATUALIZADOR_INSTALADOR.md`. |
| Protótipo PySide6 | Ainda não iniciado | A direção visual foi definida com a imagem enviada pelo responsável. |
| Testes automatizados executáveis | Ainda não criados/rodados | Permanecem como próxima etapa. |

**Links dos PRs:** [PR #1 — segurança dos dados](https://github.com/Vinizanca/monitor_do_pc/pull/1) · [PR #2 — auditoria instalador/atualizador](https://github.com/Vinizanca/monitor_do_pc/pull/2)

## 3. Limitações importantes

- As análises até aqui foram estáticas, por leitura do código.
- Não foi executado o aplicativo, instalador, atualizador, desinstalador ou coletores em Windows.
- Não foram feitos testes com hardware real, Windows 10/11 limpos, VM ou falhas induzidas.
- Portanto, nenhuma correção funcional pode ser declarada validada em execução.
- A neutralização de dados no snapshot da branch do PR #1 não elimina automaticamente valores que possam existir no histórico Git ou em artefatos/releases antigos. Essa revisão ainda está pendente.
- Nenhum PR foi mesclado e nenhuma alteração destrutiva no histórico foi realizada.

## 4. Próximas prioridades

1. Revisar histórico Git e artefatos antigos relacionados a dados pessoais, sem reescrever histórico sem autorização explícita.
2. Criar testes automatizados para parsing de ZIP, validação de scripts e funções puras.
3. Substituir o ensaio do atualizador que executa scripts por validação segura e testes isolados.
4. Fortalecer backup, troca e rollback do atualizador.
5. Criar manifesto de propriedade dos recursos criados pelo instalador e preservar recursos preexistentes na desinstalação.
6. Implementar staging e rollback da instalação principal.
7. Mapear dependências e extrair serviço de monitoramento desacoplado da interface.
8. Criar protótipo PySide6 independente com dados simulados e a referência visual fornecida.
9. Testar empacotamento, instalação, atualização e remoção em Windows 10/11 antes de substituir a interface atual.

---

# PARTE I — Auditoria técnica inicial

O conteúdo abaixo preserva o relatório técnico inicial, incluindo método, achados, revisão por módulo, arquitetura proposta e critérios de migração.

---

# Relatório técnico — Monitor do PC

- **Data da auditoria:** 31/12/2026
- **Repositório:** `Vinizanca/monitor_do_pc`
- **Branch analisada:** `main`
- **Tipo:** auditoria estática do código e da estrutura
- **Execução no Windows:** não realizada nesta etapa

## 1. Resumo executivo

O Monitor do PC já possui funcionalidades relevantes e uma separação inicial por módulos: coleta de hardware, FPS, temperaturas, histórico, overlay, localização de arquivos, limpeza, instalação e atualização.

O principal desafio é evoluir a arquitetura sem comprometer o funcionamento existente. A janela principal (`monitor_gui.pyw`) ainda coordena muitas responsabilidades, enquanto o build foi desenhado para um aplicativo Python enxuto e sem dependências externas instaladas via `site-packages`. Isso precisa ser considerado antes da adoção de PySide6.

**Recomendação:** manter a coleta e os serviços existentes, criar testes e uma camada de serviço desacoplada da interface, construir a nova interface PySide6 em paralelo e migrar gradualmente. Não realizar uma reescrita total.

## 2. Limitações e método

Esta revisão foi feita por leitura dos arquivos do repositório. Não foram executados o programa, o instalador, o atualizador, os scripts de limpeza ou os coletores em um computador Windows. Assim:

- **Achado confirmado por leitura:** comportamento diretamente visível no código ou na configuração.
- **Risco a validar:** situação plausível que depende de execução, versão do Windows, hardware ou cenário específico.
- **Recomendação:** ação proposta, ainda não implementada.

A auditoria não equivale a um teste de penetração, certificação de segurança ou garantia de ausência de defeitos.

## 3. Achados prioritários

### A-01 — Dados pessoais incluídos no repositório público

- **Gravidade:** CRÍTICA
- **Arquivo:** `6_instalador/dados_do_responsavel.txt`
- **Status:** achado confirmado por leitura anterior do arquivo.
- **Evidência:** o arquivo contém dados pessoais de identificação/contato. `7_gerar_exe/montar.py` verifica esse arquivo e, quando preenchido, copia seu conteúdo para o pacote como `dados.txt`. O instalador usa os dados para compor os termos.
- **Risco:** exposição pública e inclusão desses dados em instaladores distribuídos.
- **Ação proposta:** substituir o conteúdo versionado por valores neutros; fornecer os dados de contato por configuração privada no processo de build; revisar o histórico Git e os artefatos já publicados. Se houver credenciais ou informações que funcionem como segredo, avaliar sua substituição.
- **Validação:** buscar os dados no estado atual, no histórico e em artefatos; gerar um pacote de teste e confirmar que não contém os dados privados.

### A-02 — Instalação e desinstalação exigem testes de falha parcial

- **Gravidade:** ALTA
- **Arquivos:** `6_instalador/motor.py`, `6_instalador/instalador.pyw`
- **Status:** risco confirmado pela complexidade das operações; falhas concretas precisam de teste.
- **Evidência:** o motor copia runtime e aplicação, baixa componentes, configura tarefa agendada, firewall e grupo local, pode instalar PawnIO e grava um registro de componentes instalados. A desinstalação tenta remover essas configurações e arquivos.
- **Risco:** se uma etapa falhar depois de outra ter sido aplicada, o computador pode ficar com componentes residuais ou instalação incompleta. A desinstalação registra avisos, mas é necessário comprovar a recuperação em cada cenário.
- **Ação proposta:** mapear cada alteração do sistema, registrar o que foi criado pelo instalador, tornar as operações idempotentes e planejar rollback por etapa. Distinguir recursos preexistentes dos criados pelo Monitor.
- **Validação:** instalar e remover em Windows limpo; cancelar elevação; interromper instalação; falhar download; testar reinstalação; testar desinstalação com processo aberto; verificar tarefa, firewall, grupo, driver, atalhos e dados preservados.

### A-03 — Atualizador não substitui uma suíte de testes

- **Gravidade:** ALTA
- **Arquivo:** `1_janela_principal/atualizar.py`
- **Status:** achado confirmado por leitura.
- **Evidência:** o atualizador baixa um snapshot de commit, executa um ensaio que chama `runpy.run_path` nos arquivos Python, cria cópia anterior e copia os novos arquivos. O ensaio é útil para detectar alguns erros de carregamento, mas não representa testes unitários, integração ou inicialização real do aplicativo.
- **Risco:** uma versão pode passar pelo ensaio e falhar em uso normal; uma interrupção durante a troca pode deixar arquivos de versões diferentes.
- **Ação proposta:** adicionar testes automatizados; testar o pacote completo em processo separado; preferir implantação por diretório/versionamento e troca controlada; validar integridade e rollback.
- **Validação:** pacote válido/inválido; interrupção durante atualização; falta de espaço; arquivo bloqueado; falha de inicialização; retorno automático à versão anterior.

### A-04 — Empacotamento precisa ser redesenhado antes de incluir PySide6

- **Gravidade:** ALTA
- **Arquivos:** `7_gerar_exe/montar.py`, `.github/workflows/gerar.yml`
- **Status:** incompatibilidade de estratégia confirmada por leitura; compatibilidade final depende de protótipo.
- **Evidência:** o build copia um Python standalone e remove `site-packages` e diversos módulos da biblioteca padrão. O workflow baixa Python e PresentMon, confere hashes e gera o instalador, mas não roda testes automatizados do projeto.
- **Risco:** a interface pode funcionar na máquina de desenvolvimento e falhar no instalador por ausência de pacotes, plugins Qt ou bibliotecas nativas.
- **Ação proposta:** prototipar a distribuição PySide6 isoladamente; comparar PyInstaller, Nuitka ou `pyside6-deploy`; não remover módulos sem prova de que não são necessários; definir orçamento de tamanho e tempo de build.
- **Validação:** instalar em Windows 10 e 11 limpos, sem Python; testar plugins Qt, fontes, ícones, gráficos, atualização e desinstalação.

### A-05 — APIs internas do Windows e estruturas ctypes precisam de matriz de compatibilidade

- **Gravidade:** ALTA
- **Arquivos:** `2_medicoes/medidor.py`, `5_localizar_arquivos/localizar.py`
- **Status:** uso de APIs internas confirmado; falhas específicas são riscos a validar.
- **Evidência:** a enumeração de processos e a consulta de caminhos usam `NtQuerySystemInformation` e estruturas ctypes associadas a classes de informação do Windows.
- **Risco:** estruturas e comportamentos internos podem variar entre versões e builds do Windows.
- **Ação proposta:** encapsular essas chamadas, documentar layouts e códigos de retorno, validar tamanhos e limites, e avaliar APIs públicas alternativas quando cobrirem o caso de uso.
- **Validação:** Windows 10/11, máquina com muitos processos, processos protegidos, caminhos longos, permissões limitadas e encerramento durante a leitura.

### A-06 — Chamadas ctypes que manipulam HWND precisam declarar assinaturas

- **Gravidade:** MÉDIA/ALTA
- **Arquivos:** `2_medicoes/fps.py` e outros pontos que chamam APIs Win32.
- **Status:** risco identificado por inspeção; reproduzir em Windows 64 bits.
- **Evidência:** `pid_em_primeiro_plano()` usa `GetForegroundWindow` e `GetWindowThreadProcessId` sem declarar explicitamente todos os tipos de retorno e argumentos. Handles de janela são valores do tamanho de ponteiro.
- **Risco:** conversões implícitas de ctypes podem truncar ou converter incorretamente handles em ambientes 64 bits.
- **Ação proposta:** declarar `argtypes` e `restype` de forma consistente para APIs Win32, usando tipos de `ctypes.wintypes`.
- **Validação:** alternar entre janelas e jogos em Windows 64 bits; comparar PID retornado com o Gerenciador de Tarefas.

## 4. Revisão por módulo

### 4.1 Aplicação principal e interface

**Arquivos:** `1_janela_principal/monitor_gui.pyw`, `desenho.py`, `tela.py`, `tema.py`, `aparencia.py`, `lista_processos.py`, `alertas.py`, `janela_graficos.py`, `relatorio.py`.

- `monitor_gui.pyw` coordena fila de leituras, coleta, histórico, FPS, temperaturas, alertas, partidas, overlay, animação e encerramento. A classe principal herda de vários mixins de interface e serviços.
- `tela.py` reaproveita itens do Canvas e altera apenas o que mudou. É uma otimização que deve ser considerada na migração.
- `tema.py` centraliza opções e cores; deve ser preservado como fonte de configuração durante a transição.
- As janelas de gráficos e relatórios ainda dependem de Tkinter.
- A atualização da interface precisa continuar fora das threads de coleta; a futura interface Qt deve usar sinais/eventos para entregar dados à thread visual.

**Ação:** extrair primeiro um serviço de monitoramento e modelos de dados independentes da UI. Não converter cada arquivo Tkinter isoladamente sem definir antes o contrato de dados.

### 4.2 Medição de hardware

**Arquivos:** `2_medicoes/medidor.py`, `temperaturas.py`, `pecas.py`.

- `medidor.py` reúne leituras do Windows e usa thread de coleta, fila e intervalo econômico quando a janela está minimizada.
- Os contadores PDH são inicializados e encerrados pelo coletor. É necessário testar contadores indisponíveis e instâncias que mudam.
- `temperaturas.py` consulta o servidor local do LibreHardwareMonitor e mantém a leitura em thread própria.
- A thread de temperatura usa espera de dois segundos e não é aguardada explicitamente no encerramento. É uma melhoria de ciclo de vida, não um defeito comprovado.
- A seleção de sensores depende dos identificadores e nomes fornecidos pelo Libre; modelos de hardware diferentes podem expor sensores distintos.

**Ação:** manter os módulos, definir interfaces estáveis, tratar sensor ausente como dado indisponível e criar testes com amostras reais anonimizadas/simuladas.

### 4.3 FPS e partidas

**Arquivos:** `2_medicoes/fps.py`, `partida.py`.

- O FPS depende do executável PresentMon e do formato CSV produzido por ele.
- A leitura usa uma thread para consumir stdout e mantém janelas de amostras para FPS atual e 1% low.
- `fechar()` solicita o encerramento do processo; o encerramento completo deve ser testado para garantir que não fique processo órfão.
- `partida.py` detecta jogos em tela cheia, acompanha PID e gera relatórios. A identificação por PID deve ser testada em casos de encerramento abrupto e troca/reutilização de PID.

**Ação:** testar PresentMon ausente, sem permissão, jogo abrindo/fechando, múltiplas janelas, alt-tab, troca de resolução e sessão curta.

### 4.4 Histórico

**Arquivos:** `4_historico/historico.py`, `graficos.py`.

- A gravação usa CSV e a compactação cria arquivo temporário, valida o ZIP e substitui o destino com `os.replace`.
- O processo tenta preservar dados pendentes quando a compactação falha.
- Os gráficos aceitam históricos antigos com menos colunas.

**Ação:** priorizar testes automatizados de corrupção, CSV vazio, arquivo aberto, falha de permissão, interrupção no meio da compactação e migração de formatos antigos.

### 4.5 Overlay

**Arquivo:** `3_balao_flutuante/overlay.py`.

- O overlay usa uma janela Tkinter separada e `RegisterHotKey`, sem injetar código no jogo.
- O registro de atalho pode falhar quando a combinação já está ocupada; o programa apresenta aviso.
- A interação com janelas topmost, transparência e múltiplos monitores depende de comportamento do Windows.

**Ação:** validar jogos em tela cheia, modo janela sem bordas, dois monitores, DPI/escala, troca de canto e liberação do atalho no encerramento.

### 4.6 Limpeza e localização

**Arquivos:** `5_localizar_arquivos/limpeza.py`, `janela_limpeza.py`, `localizar.py`, `janela_localizar.py`.

- A limpeza limita as categorias e pastas, evita seguir links/junções, ignora arquivos recentes e pede confirmação antes da exclusão.
- Há verificações novamente antes de apagar. Ainda é necessário testar condições de corrida em que arquivo/pasta muda entre inspeção e exclusão.
- A limpeza profunda usa comandos administrativos e confirmação própria.
- A localização de arquivos consulta processos e verifica assinatura/hash; o texto do projeto esclarece que assinatura ou hash não garantem que um arquivo seja seguro.

**Ação:** criar testes com diretórios temporários controlados; nunca testar exclusão em pastas reais do sistema na primeira rodada.

### 4.7 Instalador, privacidade e permissões

**Arquivos:** `6_instalador/motor.py`, `instalador.pyw`, `termos.py`.

- Downloads de LibreHardwareMonitor e PawnIO têm hashes esperados no código.
- A tarefa agendada pode abrir o Libre com privilégio elevado; PawnIO é driver e exige atenção especial.
- A inclusão no grupo local e a regra de firewall alteram configurações do Windows.
- Os termos e README descrevem essas operações e as comunicações de rede.
- É necessário confirmar que a desinstalação remove somente itens criados pelo próprio Monitor e preserva recursos preexistentes.

**Ação:** matriz de consentimento por componente, menor privilégio, registro de alterações, testes de reversão e revisão dos textos de privacidade com o comportamento implementado.

## 5. CI, branches e testes

- O workflow `.github/workflows/gerar.yml` gera o instalador após push em `main` ou execução manual.
- O workflow confere hashes dos arquivos baixados e publica o executável como artefato.
- Não foi identificada uma suíte de testes automatizados na árvore analisada.
- A consulta anterior indicou que `main` não estava protegida.

**Recomendação:** adicionar testes Python antes do build; separar validações rápidas (lint/imports/testes unitários) da validação de empacotamento; usar branches de trabalho e Pull Requests. Proteger `main` depois de combinar o fluxo com o responsável.

## 6. Arquitetura de destino sugerida

```text
monitor_do_pc/
├── app/
│   ├── core/
│   │   ├── monitor_service.py
│   │   ├── data_models.py
│   │   └── events.py
│   ├── collectors/
│   │   ├── cpu.py
│   │   ├── gpu.py
│   │   ├── memory.py
│   │   ├── disks.py
│   │   ├── network.py
│   │   ├── temperatures.py
│   │   └── fps.py
│   ├── services/
│   │   ├── history.py
│   │   ├── games.py
│   │   ├── alerts.py
│   │   ├── updater.py
│   │   └── cleanup.py
│   ├── ui/
│   │   ├── main_window.py
│   │   ├── pages/
│   │   ├── components/
│   │   ├── dialogs/
│   │   └── theme/
│   └── main.py
├── installer/
├── tests/
├── resources/
├── docs/
└── .github/
```

Esta é uma arquitetura-alvo, não uma solicitação para mover os arquivos imediatamente. A pasta atual `testes/` deste repositório é o quadro de planejamento e não deve ser confundida com a futura suíte executável de testes, que poderá ficar em `tests/`.

## 7. Critérios para considerar a migração segura

1. A coleta antiga e a nova camada de serviço produzem dados equivalentes.
2. A interface nunca bloqueia durante leitura de sensores, histórico ou processos.
3. Threads e processos auxiliares encerram corretamente.
4. Dados históricos antigos continuam legíveis.
5. O instalador funciona em Windows limpo sem Python instalado.
6. Atualização com falha consegue retornar à versão anterior.
7. Limpeza e desinstalação preservam dados e componentes que não pertencem ao Monitor.
8. A nova UI não aumenta desnecessariamente o consumo do próprio monitor.
9. Windows 10 e Windows 11 são testados antes de uma release.

## 8. Decisões recomendadas

- **Interface:** PySide6, condicionada ao protótipo e à validação do empacotamento.
- **Migração:** gradual e paralela; manter a versão Tkinter operacional até a substituta passar nos testes.
- **Prioridade:** estabilidade e novas funcionalidades em paralelo, com foco em não quebrar os recursos existentes.
- **Controle de mudanças:** PRs pequenos, revisão cruzada entre Bob e Claude e validação final no Windows pelo responsável.

## 9. Próxima revisão

Este relatório é a linha de base da auditoria. Quando uma tarefa for implementada, atualizar o plano com o commit/PR e evidência do teste. Achados que não forem reproduzidos devem continuar identificados como riscos até serem validados, e não ser apresentados como defeitos confirmados.


---

# PARTE II — Revisão específica do atualizador e instalador

O conteúdo abaixo incorpora a revisão posterior, sem apagar nem substituir os achados da auditoria inicial.

---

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
