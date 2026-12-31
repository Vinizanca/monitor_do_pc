# ======================================================================
# TERMOS DE USO E AVISO DE PRIVACIDADE (LGPD) mostrados pelo instalador.
# ======================================================================
"""Termos de Uso e Aviso de Privacidade do Monitor do PC."""
VERSAO = "1.6"
DATA = "dezembro de 2026"


# Monta os termos com o nome e o contato do responsavel.
def texto(nome, contato):
    return f"""TERMOS DE USO E AVISO DE PRIVACIDADE DO MONITOR DO PC
Versão {VERSAO} - {DATA}

Leia com atenção. Ao marcar "Li e concordo" e continuar, você declara que entendeu e aceita estes termos. Se não concordar, feche o instalador: nada será instalado.

1. QUEM SOMOS
O Monitor do PC ("Programa") é oferecido por {nome}, e-mail de contato: {contato} ("Responsável"). Este é o canal para dúvidas, pedidos e reclamações sobre estes termos e sobre privacidade.

2. O QUE O PROGRAMA FAZ
Mostra em tempo real o desempenho do seu computador: uso de processador, memória, placa de vídeo e discos, rede, temperaturas, FPS (quadros por segundo) e quais programas mais consomem recursos. Também grava um histórico dessas medições no seu computador e permite localizar o arquivo de um programa em execução e verificá-lo (assinatura digital e código SHA-256).

3. QUAIS DADOS SÃO TRATADOS
a) Medições de desempenho e temperaturas do seu equipamento.
b) Nomes dos programas e processos em execução e os caminhos dos seus arquivos. Esses nomes podem revelar hábitos de uso e, em alguns casos, informações pessoais.
c) Registro do seu aceite a estes termos (data, hora e versão), guardado só no seu computador.
Não coletamos nome, CPF, e-mail, localização, conteúdo de arquivos, senhas, teclas digitadas nem imagens da tela. O Programa não usa dados sensíveis (art. 5º, II, da LGPD).

4. ONDE OS DADOS FICAM E PARA ONDE VÃO
Todos os dados ficam somente no seu computador. O Responsável não recebe, não acessa e não vende nenhum dado seu. O Programa não tem telemetria, publicidade nem rastreamento, e não envia o histórico a ninguém. A leitura dos sensores usa um servidor local restrito ao próprio computador (127.0.0.1, porta 8085).
Há apenas as seguintes comunicações, todas sob o seu controle:
 - Durante a instalação, os componentes marcados (LibreHardwareMonitor e PawnIO) são baixados das páginas oficiais dos autores no GitHub. O GitHub trata seu endereço IP conforme a própria política de privacidade.
 - Enquanto o medidor de ping estiver marcado em "O que mostrar", o Programa envia um sinal (ping) ao servidor público 1.1.1.1, da Cloudflare, a cada 2 segundos. Desmarque o item para desligar.
 - Ao abrir, o Programa consulta o GitHub e baixa a versão nova, se houver, para avisar você. Também faz isso quando você clica em "Atualizar". Ela só é instalada se você confirmar. Para desligar o aviso, desmarque a opção em Configurações, em "O que mostrar". O GitHub recebe seu endereço IP.
 - Se você clicar em "Consultar no VirusTotal", seu navegador abre o site do VirusTotal com o código SHA-256 do arquivo. O arquivo não é enviado, mas o VirusTotal recebe o código e seu endereço IP, conforme a política dele.

5. FINALIDADE E BASE LEGAL (LGPD, Lei nº 13.709/2018)
Os dados são usados apenas para exibir e registrar o desempenho do seu computador, a seu pedido. As bases legais são o seu consentimento (art. 7º, I), dado neste aceite, e a execução do uso do Programa que você solicitou (art. 7º, V). Tratamos o mínimo necessário (art. 6º, III) e por tempo limitado ao uso do Programa.

6. SEUS DIREITOS
Você pode, a qualquer momento (art. 18 da LGPD): confirmar e acessar seus dados, corrigi-los, pedir sua anonimização, bloqueio ou eliminação, e revogar o consentimento. Como os dados ficam no seu computador, você exerce esses direitos diretamente: o histórico é o arquivo historico.zip, na pasta de instalação; na desinstalação você pode escolher apagá-lo, junto com as configurações. Revogar o consentimento é desinstalar o Programa. Para qualquer dúvida, escreva para {contato}. Você também pode reclamar à Autoridade Nacional de Proteção de Dados (www.gov.br/anpd).

7. O QUE SERÁ INSTALADO E ALTERADO NO SEU COMPUTADOR
A área Limpeza, em Configurações, só age quando você pede: apaga, depois da sua confirmação, arquivos temporários, registros de erro, caches (internet, apps, Edge, miniaturas e sombreadores), sobras de drivers, downloads do Windows Update, cache de Otimização de Entrega e o conteúdo da Lixeira que você marcar (não há como desfazer), e pode desativar ou reativar programas que iniciam com o Windows.
Os componentes aparecem na próxima tela, com a explicação de cada um e a escolha do que instalar. Alguns exigem permissão de administrador, que o Windows pedirá na hora: um driver de acesso ao hardware (PawnIO), uma tarefa agendada que abre o leitor de temperaturas com privilégios elevados, a inclusão da sua conta no grupo "Usuários de log de desempenho" e uma regra de firewall. Instale somente o que entender e desejar. Tudo pode ser removido pelo desinstalador, em "Aplicativos instalados" do Windows.

8. USO ADEQUADO
Use o Programa apenas em computadores seus ou com autorização de quem os administra. O Programa não é antivírus e não garante que um arquivo seja seguro: uma assinatura válida ou um código desconhecido no VirusTotal não provam segurança. Em caso de dúvida, use um antivírus e não apague arquivos do Windows por conta própria.

9. COMPONENTES DE TERCEIROS
O Programa usa PresentMon (Intel, licença MIT) para medir FPS e pode instalar LibreHardwareMonitor (licença MPL 2.0) e PawnIO. Inclui também o Python (licença PSF). Eles pertencem aos seus autores e têm licenças e termos próprios, que prevalecem sobre estes em relação a eles. O Responsável não os controla.

10. DIREITOS AUTORAIS
O Programa é protegido pela Lei nº 9.609/1998 (Lei do Software) e pela Lei nº 9.610/1998. Ele é software livre, distribuído sob a licença MIT: você pode usar, copiar, modificar e redistribuir, desde que mantenha o aviso de autoria e o texto da licença (arquivo LICENSE).

11. RESPONSABILIDADE
O Programa é fornecido no estado em que se encontra, sem garantia de funcionamento ininterrupto ou livre de erros. Os valores exibidos são estimativas e podem diferir de outros programas. Não nos responsabilizamos por danos indiretos nem por uso diferente do descrito, na medida permitida pela lei. Nada nestes termos exclui ou limita direitos que a lei brasileira garante a você, inclusive os do Código de Defesa do Consumidor (Lei nº 8.078/1990), nem a responsabilidade por dolo ou culpa grave.

12. SEGURANÇA
Adotamos medidas razoáveis para proteger o Programa (limitação do servidor de sensores ao computador local, bloqueio opcional de acesso externo, arquivos de administrador gravados em pasta protegida). Em caso de incidente de segurança que possa afetar você, comunicaremos pelo canal de contato, conforme o art. 48 da LGPD.

13. MENORES DE IDADE
O Programa não é direcionado a crianças. Menores de 18 anos devem usá-lo com ciência e autorização de um responsável legal (art. 14 da LGPD).

14. MUDANÇAS
Podemos atualizar estes termos. Mudanças relevantes serão informadas com nova versão do instalador, e um novo aceite será pedido.

15. LEI E FORO
Estes termos seguem a lei brasileira. Fica eleito o foro do seu domicílio, conforme o art. 101, I, do Código de Defesa do Consumidor.
"""
