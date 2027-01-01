"""Termos de Uso e Aviso de Privacidade do Monitor do PC."""
VERSAO = "1.8"
DATA = "janeiro de 2027"


def texto_uso(nome, contato):
    return f"""TERMOS DE USO DO MONITOR DO PC
Versão {VERSAO} - {DATA}

1. RESPONSÁVEL E CONTATO
O Monitor do PC ("Programa") é disponibilizado por {nome} ("Responsável"). Canal para dúvidas, suporte, privacidade e relatos de falhas: {contato}.
O aceite destes termos é necessário para prosseguir com a instalação. O Aviso de Privacidade é apresentado separadamente para sua ciência; essa ciência não constitui autorização genérica de tratamento de dados.

2. FINALIDADE E FUNCIONAMENTO
O Programa monitora desempenho e recursos de computadores Windows 10 e 11 de 64 bits, incluindo CPU, GPU, memória, discos, rede, temperaturas, FPS e processos. Pode gerar histórico e relatórios de partidas, localizar executáveis, verificar suas assinaturas digitais e calcular SHA-256. Alguns recursos dependem do hardware, do Windows e dos componentes selecionados.
O Programa não substitui antivírus, ferramentas profissionais de diagnóstico ou os mecanismos de proteção do Windows. Uma assinatura válida ou um resultado de consulta por hash não garantem que um arquivo esteja livre de ameaças.

3. LICENÇA DE USO
O código próprio do Monitor do PC é disponibilizado sob licença MIT (arquivo LICENSE), que permite uso, cópia, alteração e redistribuição, inclusive comercial, observada a preservação dos avisos e do texto da licença. Os direitos de terceiros permanecem preservados. Estes termos não restringem os direitos concedidos pela licença MIT.
Use as funcionalidades do Programa somente em equipamentos próprios ou para os quais você tenha autorização. Respeite a legislação e políticas de segurança aplicáveis ao equipamento.

4. INSTALAÇÃO E PERMISSÕES
A tela de componentes identifica os itens obrigatórios e opcionais, seus efeitos e as dependências. Revise os itens pré-selecionados antes de instalar. Determinados recursos podem exigir autorização administrativa do Windows.
Conforme sua seleção, o instalador pode baixar e instalar LibreHardwareMonitor e PawnIO (driver de acesso ao hardware), criar uma tarefa agendada para leitura dos sensores com privilégios elevados, incluir sua conta no grupo de log de desempenho, criar uma regra de firewall e um atalho. O Modo Gamer opcional cria a tarefa ModoGamerRede como SISTEMA e verifica localmente os processos da conta a cada dez segundos, mesmo com o aplicativo fechado. Durante jogos compatíveis, limita a 10% os downloads de fundo da Otimização de Entrega do computador com configuração padrão. O controle pode ser desligado em Otimização > Jogo e rede. O instalador confere os hashes esperados dos downloads de LibreHardwareMonitor e PawnIO. Não desative os mecanismos de segurança do Windows para instalar o Programa.

5. LIMPEZA E INICIALIZAÇÃO
A ferramenta de limpeza pode apagar arquivos temporários, registros de erro, caches, sobras de drivers, downloads do Windows Update, cache de Otimização de Entrega e conteúdo da Lixeira selecionados pelo usuário. Certas operações exigem privilégios administrativos. A limpeza pode ser irreversível, remover informações úteis para diagnóstico ou exigir que caches sejam recriados.
Confira os itens selecionados e mantenha cópias dos dados importantes antes de confirmar. A ferramenta também pode alterar o estado de inicialização de programas com o Windows; revise os programas antes de desativá-los ou reativá-los. Se houver dúvida, não execute a operação.

6. ATUALIZAÇÕES, SUPORTE E SEGURANÇA
O Programa está em desenvolvimento. Consulte o repositório oficial https://github.com/Vinizanca/monitor_do_pc para informações sobre versões, falhas e avisos de segurança. O instalador atual não possui assinatura digital própria; não ignore alertas do antivírus ou do Windows.
O atualizador interno só funciona quando a chave pública de publicação foi instalada por um canal confiável. Consulta o GitHub ao abrir o programa e ao clicar em Atualizar; somente pacotes com assinatura válida, versão não regressiva e confirmação do usuário podem ser aplicados. Alterações dos documentos de uso e privacidade exigem novas confirmações. A atualização substitui somente o código do aplicativo, preservando dados locais e componentes existentes. Versões antigas podem ter outro atualizador; recomendamos não utilizá-lo.
O canal de contato indicado na seção 1 recebe solicitações de suporte e relatos de falhas. Não há garantia de prazo de atendimento ou de novas versões, sem prejuízo das obrigações legais aplicáveis.

7. COMPONENTES DE TERCEIROS
O Programa utiliza PresentMon (Intel, licença MIT), Python (PSF e licenças de dependências), Tcl/Tk e, opcionalmente, LibreHardwareMonitor (MPL 2.0) e PawnIO. O código-fonte do driver PawnIO tem licença GPL com condições próprias; a edição e o instalador oficiais devem ser utilizados conforme seus respectivos termos. As licenças e avisos aplicáveis a cada componente devem ser preservados.
Fontes oficiais: https://github.com/GameTechDev/PresentMon ; https://www.python.org ; https://www.tcl.tk ; https://github.com/LibreHardwareMonitor/LibreHardwareMonitor ; https://pawnio.eu .
O uso de componentes de terceiros não exclui as responsabilidades do Responsável previstas na legislação.

8. LIMITAÇÕES E RESPONSABILIDADE
Os valores exibidos são estimativas e podem variar conforme equipamentos, drivers e sistema operacional. Não há promessa de funcionamento contínuo ou livre de falhas. Use os resultados como informação auxiliar, não como garantia de segurança ou integridade dos dados.
Nenhuma disposição destes termos exclui ou limita a responsabilidade que a legislação imponha ao Responsável, inclusive por defeitos, danos, dolo ou culpa, nem implica renúncia de direitos indisponíveis. A licença MIT é aplicada na extensão permitida pela legislação.

9. DESINSTALAÇÃO
Acesse Configurações do Windows > Aplicativos instalados e selecione Monitor do PC. O assistente permite escolher a exclusão de histórico e configurações e, quando aplicável, a remoção do PawnIO instalado pelo Programa. Outros aplicativos podem depender desse driver. A remoção de componentes administrativos pode exigir autorização do Windows e apresentar avisos de falha. Confira o resultado antes de considerar os dados ou componentes removidos.

10. MENORES, ALTERAÇÕES E LEGISLAÇÃO
O Programa não é destinado especificamente a crianças. Crianças e adolescentes devem contar com orientação e autorização de responsável legal quando aplicável, observando-se seu melhor interesse.
Mudanças nos termos serão identificadas por versão e data. O instalador apresenta o documento vigente para aceite; mudanças que exijam novo aceite ou consentimento devem ser apresentadas ao usuário antes do tratamento correspondente. O aceite anterior não autoriza automaticamente novas finalidades.
Aplica-se a legislação brasileira, especialmente as Leis 9.609/1998, 9.610/1998, 13.709/2018 e, quando aplicável, 8.078/1990. Ficam preservadas as competências legais e a escolha de foro assegurada ao consumidor.
"""


def aviso_privacidade(nome, contato):
    return f"""AVISO DE PRIVACIDADE DO MONITOR DO PC
Versão {VERSAO} - {DATA}

1. RESPONSÁVEL E ESCOPO
Responsável pelo projeto: {nome}. Contato para privacidade e exercício de direitos: {contato}.
Este aviso explica os dados tratados pela versão distribuída do Programa. Quando aplicável, o Responsável atua como controlador dos dados cujo tratamento determina, inclusive no atendimento direto ao usuário. Em equipamentos de organizações, o administrador também pode possuir responsabilidades próprias.
A ciência deste aviso não equivale a consentimento genérico.

2. DADOS PROCESSADOS NO COMPUTADOR
O Programa processa localmente medições de desempenho, identificação de hardware, temperaturas, nomes e caminhos de processos e programas, configurações, data e hora de medições, nomes de jogos, duração e estatísticas de partidas. O histórico registra medições e nomes de programas em execução; os relatórios podem identificar o jogo e outro programa que consumiu recursos. O Programa conserva localmente o registro de aceite dos termos e ciência deste aviso, com a data, hora e versão.
A verificação de SHA-256 lê os bytes do executável localmente para calcular um identificador. Não foi projetado para coletar conteúdo de documentos pessoais, CPF, senhas, digitação ou imagens de tela. Nomes e caminhos podem, incidentalmente, revelar nomes de usuário, hábitos ou outras informações pessoais, inclusive sensíveis.

3. ARMAZENAMENTO LOCAL E FINALIDADES
As medições, históricos, relatórios de partidas e configurações ficam no computador do usuário. Não existe envio automático desses registros ao Responsável, cadastro obrigatório, servidor próprio de históricos, publicidade ou telemetria do Monitor do PC.
Os dados servem à visualização do desempenho, diagnóstico, geração de relatórios, personalização e operação do Programa. Na instalação padrão, o histórico consolidado fica em historico.zip na pasta de instalação; CSVs de sessão e configurações ficam em %LOCALAPPDATA%\\MonitorPC. Os relatórios mantêm até 20 partidas. O histórico geral não possui prazo automático de expiração e pode ser preservado após a desinstalação, conforme sua escolha.
O Programa não controla cópias que você ou o sistema operacional produzam, nem serviços externos utilizados independentemente.

4. COMUNICAÇÕES EXTERNAS
As conexões abaixo não enviam o histórico de desempenho ao Responsável. Os serviços de destino podem tratar dados técnicos, como endereço IP, data e horário das solicitações, conforme suas próprias políticas:
- GitHub: downloads dos componentes selecionados durante a instalação. Quando o canal autenticado estiver configurado, o Monitor consulta o manifesto de atualização no GitHub ao iniciar e ao clicar em Atualizar, e baixa o pacote assinado quando há nova versão. Não envia nenhuma medição, histórico, configuração ou identificador de hardware nessas consultas.
  https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement
- Cloudflare: enquanto o medidor de ping estiver visível no monitor ou no balão, o Programa envia uma solicitação ICMP ao endereço público 1.1.1.1 aproximadamente a cada dois segundos. A medição pode estar habilitada por padrão. Para interrompê-la, desmarque Ping nas duas áreas em Configurações.
  https://www.cloudflare.com/privacypolicy/
- VirusTotal: ao clicar em "Consultar no VirusTotal", seu navegador abre o serviço com o SHA-256 do arquivo. O Programa não envia o arquivo original. O serviço pode receber o hash, o IP e outros dados do navegador. A eventual utilização posterior do site ocorre sob suas próprias condições.
  https://www.virustotal.com/gui/privacy-policy
Esses serviços podem processar dados fora do Brasil. Quando uma comunicação configurar transferência internacional sob responsabilidade do Responsável, deve observar os mecanismos legais previstos na LGPD. Não utilizamos essas comunicações para coletar históricos ou criar perfis de usuários.

5. BASES LEGAIS E ATENDIMENTO
Quando o tratamento de dados pessoais estiver sujeito à Lei 13.709/2018 (LGPD), as operações necessárias à funcionalidade solicitada podem apoiar-se na execução contratual (art. 7º, V), conforme o caso. Obrigações legais aplicáveis podem fundamentar operações específicas (art. 7º, II); solicitações de suporte e segurança podem ser tratadas nas bases pertinentes, conforme finalidade e necessidade. Quando for necessário consentimento, ele deve ser específico, informado e revogável, sem ser presumido pelo aceite dos termos.
Se você entrar em contato com o Responsável, seu endereço de e-mail, mensagem e anexos voluntariamente fornecidos poderão ser tratados para responder à solicitação, investigar falhas e cumprir obrigações aplicáveis. Não envie senhas, chaves, CPF ou históricos completos sem necessidade. Os dados de atendimento serão conservados pelo período necessário à solicitação ou a obrigações legais aplicáveis.

6. DIREITOS, CONTROLE E RETENÇÃO
Você pode exercer os direitos aplicáveis do art. 18 da LGPD, incluindo confirmação, acesso, correção, anonimização, bloqueio, eliminação, portabilidade, informações sobre compartilhamento e revogação de consentimento, observadas as hipóteses legais.
Como os históricos são locais, o Responsável não possui cópias para fornecer ou apagar remotamente. Você pode acessar os arquivos locais e optar por apagar histórico e configurações na desinstalação. Para interromper imediatamente novos registros, feche o Programa. A exclusão definitiva exige conferir os arquivos restantes, cópias e eventuais avisos de falha. O aplicativo ainda não oferece todos os controles granulares de retenção e exclusão.
Para informações, solicitações de direitos ou revogação de eventual consentimento, utilize {contato}. Você também pode recorrer à ANPD: https://www.gov.br/anpd/ .

7. SEGURANÇA E INCIDENTES
O Programa procura limitar a leitura dos sensores ao computador local e oferece proteção adicional por regra de firewall, conforme a instalação selecionada. Nenhum software é imune a falhas ou ataques; mantenha o Windows atualizado e use apenas versões de procedência conhecida.
Quando houver incidente de dados pessoais sob responsabilidade do Responsável que possa causar risco ou dano relevante, a comunicação à ANPD e aos titulares observará o art. 48 da LGPD e a Resolução CD/ANPD nº 15/2024, inclusive os prazos e formas legalmente aplicáveis. Se não for viável identificar os afetados individualmente, serão utilizados os meios de divulgação cabíveis, conforme a regulamentação.

8. CRIANÇAS E ADOLESCENTES
O Programa não é destinado especificamente a crianças. Caso haja tratamento de dados pessoais de crianças ou adolescentes, deve prevalecer seu melhor interesse e serem observadas as bases legais e salvaguardas aplicáveis do art. 14 da LGPD.
"""


def pode_avancar(aceite, ciencia):
    """O aceite dos termos e a ciência do aviso são registros distintos."""
    return bool(aceite and ciencia)


def texto(nome, contato):
    """Exibe os dois documentos no instalador, preservando a API existente."""
    return texto_uso(nome, contato) + "\n" + aviso_privacidade(nome, contato)
