# Atualização manual e novo aceite (01/01/2027)

O instalador identifica uma instalação existente pelo executável e pelo módulo principal. Nesse caso, abre os Termos de Uso e o Aviso de Privacidade v1.7 com duas confirmações independentes, sem selecionar ou reinstalar componentes opcionais.

Após a confirmação, prepara os arquivos em uma pasta temporária no mesmo volume e substitui somente a aplicação, o runtime e os documentos de aceite. Em falhas de troca recuperáveis, restaura os arquivos anteriores. Se a recuperação falhar, guarda a cópia anterior e informa seu caminho. Recomenda fechar normalmente o monitor antes de atualizar; não o encerra à força.

Preserva o histórico, configurações, componentes opcionais e os indicadores de propriedade de componentes no registro local. Não há download automático ou alterações de permissões na atualização. O registro de aceite continua exclusivamente local. O atualizador interno permanece suspenso enquanto não houver um canal autenticado.

Validação: 17 testes unitários executados localmente (incluindo recusa sem ambos os aceites, preservação de dados e rollback), compilação sintática aprovada. A verificação de interface no Windows foi ampliada e deverá ser executada pelo CI. Uma interrupção abrupta do processo ou do computador durante a troca ainda pode exigir recuperação manual; o instalador de teste permanece sem assinatura digital.
