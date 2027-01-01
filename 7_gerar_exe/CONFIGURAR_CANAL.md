# Configuração única (responsável)
1. Confirme a proteção da branch main, exija testes (e revisão por outro colaborador, quando houver) e restrinja quem pode alterar workflows. Use 2FA.
2. No GitHub do repositório, Settings > Environments, crie o ambiente `monitor-update`. Em Deployment branches and tags, restrinja a branch `main` (sem tags). Não crie segredo de teste nem reutilize chave existente. Não configure aprovação manual se deseja publicação automática; isso reduz a separação de poderes entre autor e publicador.
3. No Windows, use GitHub CLI oficial (https://cli.github.com/) e execute `gh auth login` na conta Vinizanca. O patch não instala o CLI.
4. Feche o Monitor, extraia o patch de configuração, abra Configurar atualizações.cmd, leia os documentos e confirme. A chave é criada localmente e enviada ao ambiente pelo CLI sem aparecer na conversa. A chave pública fica fora da pasta do código.
5. No GitHub Actions, execute manualmente **Publicar atualização autenticada** em main uma vez. Após sucesso, abra o Monitor e confirme a atualização disponível. As próximas publicações de código são automáticas após testes.
6. Se houver falha, não substitua a chave existente nem desative proteções. Guarde o caminho de recuperação informado pelo patch. Nunca compartilhe a chave privada.
