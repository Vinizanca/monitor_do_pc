# Relatório — navegação integrada

## Objetivo
A pedido de Zanca, Histórico, Aparência e Configurações devem substituir o conteúdo central, sem abrir janelas separadas.

## O que foi feito
- Abas com o mesmo cabeçalho, menu lateral, destaque ativo e faixa de temas do Painel Futurista.
- Histórico e Aparência com páginas próprias e Configurações com seis subáreas internas. O último assunto é preservado ao voltar.
- Páginas criadas sob demanda e reaproveitadas; rolagem interna quando os controles excedem o espaço; gráfico histórico redimensionável.
- Preferências, configurações, listagem de programas, limpeza, histórico e alerta preservados. As confirmações de limpeza e a escolha de cor continuam diálogos nativos por segurança e familiaridade.
- Sem mudança no motor de coleta, armazenamento ou atualizador.

## Validação
- Compilação Python: aprovada.
- Seis testes automatizados locais: aprovados; seis temas, quatro dimensões, seis abas, navegação e sensores indisponíveis.
- Teste integrado Tk em Windows: aprovado, com dois tamanhos, seis temas, navegação sem Toplevel adicional, subáreas, rolagem e persistência. [Execução 53067063247](https://github.com/Vinizanca/monitor_do_pc/actions/runs/53067063247).
- A validação manual no computador de Zanca permanece pendente.
