# Disponibilização do patch único de atualizações — 01/01/2027

O workflow de publicação passou a gerar o patch de configuração no job de verificação, com permissões somente de leitura, após os testes Windows. O ZIP contém os scripts de configuração, documentação e hashes, sem executável de instalação e sem chaves privadas. A publicação de atualizações assinadas segue separada, bloqueada quando não existe chave de assinatura. A configuração do ambiente restrito e da chave no computador do responsável permanece necessária; o fluxo ponta a ponta ainda requer validação.
