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
