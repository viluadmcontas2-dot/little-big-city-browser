# Guia para agentes

Esta é a fonte canônica da edição web Java ME 1.2.1. Leia README.md. Preserve o JAR original, o identificador GloftCITY usado nos saves, o idioma e a proporção 800 × 480. Não misture versões Android. Mantenha a experiência original por padrão.

1. Crie uma branch por alteração. Preferir alterações pequenas em web/ ou overrides/. Não edite dist/.
2. Execute python tools/build.py e node --check dist/main.js. Confira os hashes de dist/version.json. Não envie segredos, perfis pessoais ou saves.
3. Teste a abertura, o toque em OK e o arrasto até o próximo diálogo. Verifique console, som e reabertura em navegador WebGPU. Registre aparelho, FPS via window.cityPerformance(), versão e limitações no PR.
4. Envie o PR. Não publique manualmente. Após o merge, compare o commit servido por version.json com main.

## Prioridades de engenharia

- Criar teste de persistência com perfil descartável e segunda abertura após concluir a primeira missão. Verificar que a cidade restaurada mantém saldo, posição e construções.
- Medir latência de toque e tempo entre quadros no Android físico. Comparar com o mesmo JAR no emulador de referência.
- Documentar os contêineres por formato. Só ativar importação de sprites após extrair e remontar sem diferenças binárias.
- Mapear classes e eventos de economia e missões com testes de equivalência. Evitar presumir que pseudocódigo recuperado compila.
