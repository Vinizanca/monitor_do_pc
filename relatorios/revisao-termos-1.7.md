# Revisão dos termos de uso e privacidade — versão 1.7

## Alterações
- Termos de Uso e Aviso de Privacidade separados, com aceite e ciência distintos no instalador.
- Registro local dos documentos e da confirmação, sem consentimento genérico.
- Transparência sobre histórico, relatórios de partidas, retenção, conexões externas, permissões, limpeza e desinstalação.
- Revisão de licenças, responsabilidade, suporte, segurança, direitos e tratamento de incidentes.
- README alinhado ao funcionamento observado. Sem novas coletas, sem telemetria ou alterações de visual do monitor.

## Integração
- Código e documentos conciliados com o PR de segurança #8; a versão integrada informa que o atualizador está suspenso.
- Teste de interface incluído no CI: verifica o estado do botão de avanço, as duas confirmações independentes e a transição à seleção de componentes, sem instalar nada.

## Referências
- LGPD: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm
- CDC: https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm
- Lei do Software: https://www.planalto.gov.br/ccivil_03/leis/l9609.htm
- ANPD: Resolução CD/ANPD nº 15/2024.

## Validação local
- Compilação sintática dos três módulos alterados e dos testes: aprovada.
- Três testes unitários: aprovados (separação dos documentos, condições de aceite e conteúdo do aviso).

## Pendências
- Revisão jurídica antes de distribuição oficial ou comercial e confirmação do canal profissional de contato.
- Melhorias de privacidade granulares, controle de retenção e exclusão, inventário das licenças e processo de incidentes.
- Migração de instalações antigas por canal verificado.
- O aceite da nova versão ocorre no instalador; não foi implementado novo aceite para instalações existentes via atualizador.
- Validação da interface em ambiente Windows e revisão dos documentos antes de publicação oficial.

Não é certificação jurídica nem declaração de conformidade plena.
