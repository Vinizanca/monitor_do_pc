# Abas integradas — plano aprovado pelo responsável

**Status: AGUARDANDO TESTE**

## Objetivo
Histórico, Aparência e Configurações devem abrir dentro da janela principal do Monitor do PC, substituindo a área de conteúdo como Monitor, Gráficos e Processos. Manter o menu lateral, cabeçalho, seletor de temas e botão de atualização.

## Implementação e segurança
- Reutilizar os controles Tkinter existentes em painéis embutidos; destacar a aba ativa e manter subáreas das configurações.
- Criar páginas sob demanda, manter estado na troca de abas, permitir rolagem quando necessário e adaptar o gráfico histórico à área disponível.
- Diálogos nativos de escolha de cor e confirmação de ações destrutivas continuam modais; o balão de jogo e alertas não são removidos.
- Alterações somente na UI e seus testes, sem modificar coleta, armazenamento, limpeza ou mecanismo de atualização.

## Validação
- Testar seis abas, seis temas, redimensionamento, retorno ao Monitor, subáreas, histórico vazio, preferência persistida e ausência de novas janelas nas abas.
- Teste integrado Tk em Windows pelo GitHub Actions. Teste manual em hardware real permanece pendente.

## Evidências
- Compilação e seis testes locais aprovados.
- Teste integrado Tk no Windows aprovado: seis abas sem pop-ups, todos os temas, subáreas, persistência e rolagem. [GitHub Actions](https://github.com/Vinizanca/monitor_do_pc/actions/runs/53067063247).
- Pendente: validação manual no hardware real. [Relatório](../relatorios/abas-integradas.md).
