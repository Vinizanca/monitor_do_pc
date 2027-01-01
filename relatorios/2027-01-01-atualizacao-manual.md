# Atualização manual e novo aceite (01/01/2027)

O instalador identifica uma instalação existente pelo executável e pelo módulo principal. Nesse caso, abre os Termos de Uso e o Aviso de Privacidade v1.7 com duas confirmações independentes, sem selecionar ou reinstalar componentes opcionais.

Após a confirmação, prepara os arquivos em uma pasta temporária no mesmo volume e substitui somente a aplicação, o runtime e os documentos de aceite. Em falhas de troca recuperáveis, restaura os arquivos anteriores. Se a recuperação falhar, guarda a cópia anterior e informa seu caminho. Recomenda fechar normalmente o monitor antes de atualizar; não o encerra à força.

Preserva o histórico, configurações, componentes opcionais e os indicadores de propriedade de componentes no registro local. Não há download automático ou alterações de permissões na atualização. O registro de aceite continua exclusivamente local. O atualizador interno permanece suspenso enquanto não houver um canal autenticado.

Validação: 17 testes unitários executados localmente (incluindo recusa sem ambos os aceites, preservação de dados e rollback), compilação sintática aprovada. A verificação de interface no Windows foi ampliada e aprovada pelo CI (GitHub Actions, execução [53087701942](https://github.com/Vinizanca/monitor_do_pc/actions/runs/53087701942)). A alteração foi integrada na [PR #13](https://github.com/Vinizanca/monitor_do_pc/pull/13). Uma interrupção abrupta do processo ou do computador durante a troca ainda pode exigir recuperação manual; o instalador de teste permanece sem assinatura digital.

## Validação no computador do responsável — 01/01/2027

- Captura apresentada pelo responsável: o instalador reconheceu uma instalação existente, exibiu os Termos de Uso e Aviso de Privacidade v1.7 e manteve o botão **Atualizar** bloqueado enquanto as confirmações estavam desmarcadas.
- Após receber a orientação para fechar o monitor, ler os documentos e executar a atualização, o responsável informou a conclusão do procedimento.
- A preservação do histórico e das configurações foi verificada pelos testes automatizados; a conferência individual desses itens, das temperaturas, FPS e ausência de erros no computador do responsável ainda não foi explicitamente documentada.
- Status: teste manual de atualização relatado como concluído; validação funcional completa em equipamento real ainda pendente. O instalador continua experimental, sem assinatura digital e com atualização automática desativada.
