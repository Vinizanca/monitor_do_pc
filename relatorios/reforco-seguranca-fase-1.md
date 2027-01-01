# Reforço de segurança — fase 1

**Estado:** proposta em revisão; sem publicação oficial.

## Alterações
- Suspensão preventiva do atualizador interno até existir um canal autenticado.
- Mantida a interface e a funcionalidade de monitoramento; mensagem explica a suspensão.
- Compilação experimental manual na main, condicionada a testes Windows.
- Actions fixadas nos commits das referências oficiais consultadas; checkout sem persistir credenciais.
- Downloads do build limitados a HTTPS e verificações SHA-256 existentes preservadas.
- Artefato identificado como experimental, acompanhado do SHA-256. Hash não substitui assinatura.
- Dependabot configurado para propor atualizações de Actions por PR.
- README e termos ajustados.

## Validação local
- Compilação sintática dos módulos Python: aprovada.
- Testes unitários: 9 aprovados, incluindo 3 de segurança do atualizador e 6 do painel.
- Teste integrado Windows e geração do instalador: pendentes de CI/execução em Windows.

## Próximas etapas
- Confirmar proteção da main e revisar permissões da conta e integrações.
- Definir chave/certificado de publicação mantidos fora do repositório público.
- Definir versões oficiais autenticadas, validação antes de executar e proteção contra regressão de versão.
- Definir versão de toolchain testada, análise estática e política de aprovação de releases.
- Comunicar usuários de instalações antigas e distribuir migração por canal verificado.
- Não publicar versão oficial antes de concluir e validar os controles.

As mudanças não certificam ausência de malware. A proteção do atualizador vale apenas para instalações que receberem a versão revisada.
