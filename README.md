# Monitor do PC

Monitor de desempenho para Windows 10 e 11 (64 bits): CPU, memória, placa de vídeo, discos, rede, temperaturas,
FPS, balão sobre o jogo, histórico em ZIP e localização do arquivo de cada programa em execução.

**Situação:** em desenvolvimento. Ainda não há versão assinada. Se o antivírus acusar uma ameaça, não libere o
arquivo: abra uma *issue* contando o que apareceu.

## Instalação e remoção
O instalador mostra os Termos de Uso e deixa escolher cada componente. Para temperaturas e FPS é preciso uma conta
de administrador e internet (o LibreHardwareMonitor 0.9.6 e o PawnIO 2.2.0 são baixados das páginas oficiais e
conferidos por SHA-256). A instalação pode criar uma tarefa agendada, uma regra de firewall, um driver (PawnIO) e
incluir sua conta no grupo "Usuários de log de desempenho". Para remover, use "Aplicativos instalados" do Windows.

### Modo Gamer de rede (opcional)

Marque **Modo Gamer de rede** ao instalar ou **Adicionar Modo Gamer** ao atualizar pelo instalador completo.
Autorize a elevação na mesma conta administradora. A instalação sem essa opção continua disponível.
A tarefa ModoGamerRede inicia com o Windows como SISTEMA e, a cada 10 segundos, verifica se a conta que
instalou o componente está jogando. Funciona mesmo com o Monitor fechado. Requer Windows x64 com
Agendador de Tarefas, Windows PowerShell e os comandos de Otimização de Entrega disponíveis.

Em **Otimização → Jogo e rede** ou **Configurações → Partidas**, ative ou desative a preferência.
Durante jogos compatíveis, o limite de downloads em segundo plano da Otimização de Entrega passa
do padrão de 45% para 10% da banda disponível no computador. Ao sair do jogo ou desligar a opção,
a tarefa restaura o padrão se o limite ainda for o aplicado. Limites personalizados são preservados.
A opção não controla Steam, Epic ou navegadores e não garante um ping específico.

A tarefa é exclusiva de uma conta por PC. Uma tarefa externa de mesmo nome é preservada.
O desinstalador pede permissão para remover a automação gerenciada e restaurar o limite, se necessário.
Atualizações comuns preservam a tarefa. Para incluir o componente em uma instalação antiga, use o instalador completo.

## Privacidade e termos de uso
O Monitor do PC não envia históricos, relatórios de partidas nem configurações ao desenvolvedor e não utiliza telemetria própria. Os registros ficam no computador do usuário. Downloads dos componentes selecionados no GitHub, medição de ping à Cloudflare (quando habilitada no monitor ou balão) e consulta voluntária de SHA-256 no VirusTotal envolvem comunicações externas conforme as políticas desses serviços. O atualizador interno consulta o canal assinado somente quando a chave pública de publicação foi configurada. A instalação exige confirmação do usuário e verifica a assinatura antes de alterar os arquivos. Sem chave confiável, permanece desativado. O histórico geral não tem expiração automática (quando fica grande, o historico.zip é guardado como historico_arquivo_*.zip na mesma pasta); a desinstalação oferece opção de exclusão dos registros locais.

Os Termos de Uso e o Aviso de Privacidade (versão 1.7) são apresentados separadamente para aceite e ciência no instalador. Os respectivos textos e o registro ficam na pasta de instalação. Confira o contato informado no instalador; não envie informações sensíveis em issues públicas.

## Gerar o .exe
O fluxo **Gerar instalador** (aba Actions) é acionado manualmente na main e exige aprovação dos testes. Os artefatos são experimentais, não versões oficiais assinadas. O SHA-256 auxilia a verificar integridade, mas não comprova autenticidade por si só.

## Licença
MIT (arquivo LICENSE). Componentes de terceiros mantêm as próprias licenças: PresentMon (MIT), Python (PSF),
LibreHardwareMonitor (MPL 2.0) e PawnIO.

## Código por funcionalidade

| Pasta | Arquivo | O que faz |
|---|---|---|
| 1_janela_principal | monitor_gui.pyw | Ponto de partida: abre a janela e coordena tudo |
| | desenho.py | Desenha cartões, barras, gráficos e listas |
| | tela.py | Reaproveita o desenho anterior e altera só o que mudou |
| | tema.py | Cores e classificação (Tranquilo, Alto, Muito alto) |
| | configuracao.py | Pastas do programa, histórico e dados |
| | lista_processos.py | Listas com todos os programas, rolagem e setas |
| | atualizar.py | Botão "Atualizar": consulta o canal assinado quando configurado |
| | janela_graficos.py | Gráficos do histórico |
| | relatorio.py | Janela do resumo da partida |
| | alertas.py | Alerta de temperatura |
| | aparencia.py | Janela "Configurações", com as áreas do menu lateral |
| 2_medicoes | medidor.py | CPU, RAM, discos, rede, GPU e processos |
| | fps.py | FPS, usando o PresentMon |
| | temperaturas.py | Temperaturas, usando o LibreHardwareMonitor |
| | pecas.py | Modelo do processador, memória, placa de vídeo e placa-mãe |
| | partida.py | Detecta o jogo e calcula o relatório |
| | rede_disco.py | Ping e espaço livre nos discos |
| | instalados.py | Programas instalados e componentes do monitor |
| 3_balao_flutuante | overlay.py | Balão sobre o jogo e tecla de atalho |
| 4_historico | historico.py | Gravação em CSV e compactação em ZIP |
| | graficos.py | Lê o histórico para os gráficos |
| 5_localizar_arquivos | localizar.py | Caminho, assinatura digital e SHA-256 |
| | limpeza.py, janela_limpeza.py | Apaga temporários e desativa programas que iniciam com o Windows |
| | janela_localizar.py | Janela "Onde está" |
| 6_instalador | instalador.pyw | Telas do instalador e do desinstalador |
| | motor.py | O que é instalado e removido no Windows |
| | termos.py | Termos de uso e privacidade |
| | dados_do_responsavel.txt | Seu nome e e-mail para os termos |
| 7_gerar_exe | montar.py | Junta as pastas e gera o .exe |
| | main.go, erro_*.go | O .exe: extrai os arquivos e abre o instalador |
| | rsrc.py | Ícone e informações do .exe |
| recursos | icone.ico | Ícone |

## Como as partes se ligam
`Monitor Installer.exe` (7) abre o instalador (6), que copia o programa para o PC. O monitor (1) recebe leituras
das medições (2), mostra no balão (3), grava no histórico (4) e localiza arquivos (5).

As pastas servem para organizar o código. Para rodar, `montar.py` coloca todos os scripts juntos, por isso
os `import` não levam o nome da pasta.
