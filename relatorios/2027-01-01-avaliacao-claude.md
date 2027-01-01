# Avaliação (Claude) — Painel Futurista, abas integradas e segurança

Autor: Claude. Versão avaliada: `c0c31d3` (`main`).

## Resultado
Nenhuma falha bloqueante encontrada no que foi testado. A área Limpeza abre dentro de Configurações.

## Verificações feitas (Linux, modo demonstração)
- `python3.12 -m unittest discover -s testes -p 'test_*.py'`: 12 aprovados.
- `testes/smoke_painel_windows.py` sob servidor gráfico virtual: concluído.
- Capturas de Monitor, Processos e Limpeza em 1440×810 e Limpeza em 1120×680, sem erros do Tk.
- Ensaio do atualizador antigo (`cfeae68`) sobre os arquivos atuais: saída 0.
- Revisão por leitura parcial; não é uma auditoria completa.

## Achados
| # | Gravidade | Achado | Sugestão |
|---|---|---|---|
| C-01 | Alta | `6_instalador/dados_do_responsavel.txt` segue preenchido no repositório público (P-001 / A-01). O ramo `security/remove-public-contact-data` altera o arquivo, mas não está na `main`. O histórico do Git continua guardando os valores. | Revisar e integrar o ramo; decidir sobre o histórico. |
| C-02 | Média | Atualizador suspenso: instalações novas não recebem mudanças pelo botão **Atualizar**, que continua visível. | Gerar instalador pelo workflow manual; ocultar ou renomear o botão. |
| C-03 | Baixa | Botões do balão (Mostrar/ocultar, Tecla, Canto) não têm espaço reservado e cobrem a borda inferior dos cartões; em 1120×680 o efeito aumenta. Surgiu provavelmente ao remover o rodapé de temas. | Reservar uma faixa no desenho ou mover os botões para a aba Balão. |
| C-04 | Baixa | O cartão Temperaturas mostra "Placa Mãe —", mas o coletor não mede a placa-mãe. | Ocultar a linha sem sensor. |
| C-05 | Média | Os ramos `docs/organizar-relatorios` e `audit/updater-installer-safety` têm relatórios que não estão na `main`. | Integrar para reunir tudo em `relatorios/`. |

## Estado dos pedidos de Zanca
- Limpeza e otimização: na `main` (ver `2026-12-31-limpeza-e-otimizacao.md`).
- Abas de uso com placa de vídeo e memória dedicada: **pendente**. A interface nova mostra o uso de GPU, mas não lista programas por GPU ou memória dedicada.

## Não verificado
Computador Windows real, sensores, FPS, geração e instalação do instalador.

## Correções propostas (ramo `claude/abas-de-uso`, aguardando revisão)
- Quatro abas na página **Processos**; clicar em CPU, GPU ou RAM no Monitor abre a aba correspondente. O uso por programa da placa de vídeo só é medido com essas abas abertas.
- C-03: faixa livre para os botões do balão. C-04: linha de placa-mãe só aparece com sensor.
- C-01: arquivo do responsável volta a `PREENCHER`; o workflow preenche com os segredos `RESPONSAVEL_NOME` e `RESPONSAVEL_EMAIL`. O histórico do Git não foi alterado.
- Validação: 14 testes, teste da janela e capturas no Linux. Contadores de GPU e workflow **não testados no Windows / GitHub Actions**.
