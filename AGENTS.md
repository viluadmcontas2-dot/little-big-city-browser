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

## Decisões e responsabilidades

Aplique Ponytail full. Resolva o pedido com a menor alteração completa, aproveite as ferramentas instaladas e mantenha testes para a lógica nova. Quando o plugin estiver ausente, siga estas mesmas regras. Uma alteração deve ter um responsável e um critério observável de sucesso.

| Pedido | Primeiro ponto de inspeção | Evidência para concluir |
| --- | --- | --- |
| Toque ou tela | web/main.js e web/index.html | Captura antes/depois e clique correto em duas dimensões |
| Imagem, som ou texto | python tools/extract.py, work/reference e overrides | Comparação de version.json e teste dentro da cena |
| Regras, missões ou IA | Classes extraídas e eventos observados | Reprodução com o mesmo estado inicial e resultado esperado |
| Motor | vendor/runtime e licença correspondente | Versão de origem, alteração documentada e comparação de desempenho |
| Produção | .github/workflows/pages.yml e version.json | SHA e hash do JAR nos dois domínios |

## Produção

O endereço principal é https://little-big-city-browser.workspace-de-7046.chatgpt.site/ . O Sites lê os arquivos públicos de https://viluadmcontas2-dot.github.io/little-big-city-browser/ . A aplicação é toda publicada pela main. O encaminhamento do Sites só precisa ser reconfigurado se o endereço de origem mudar. Cada domínio tem armazenamento separado. Para continuar uma cidade, volte ao mesmo endereço e perfil.

- Antes de editar, confira git status e a versão em produção. Trabalhe em branch isolada e preserve alterações de outros agentes.
- Antes de integrar, execute python tools/test_build.py, python tools/build.py e node --check dist/main.js. Confira se os arquivos alterados correspondem ao pedido. Não publique material de pesquisa privado.
- Após integrar, aguarde o workflow. Consulte /version.json em cada base e compare commit com git rev-parse origin/main. Verifique a soma SHA-256 de game.jar contra game no inventário.
- Se o jogo regredir, reverta a alteração com git revert em uma branch e abra PR. Preserve os dados do usuário. Não force push. Uma publicação bem-sucedida não comprova compatibilidade de saves.

## Limites entre componentes

Leia engineering/README.md. O código de referência editável é gerado por engineering/bytecode.py. O ateliê depende de engineering/catalogue.py. Execute-o depois do build, rode as suítes em .github/workflows/pages.yml e confira a seleção de imagens no celular. Em mudanças de saldo, valide o saldo visível no tutorial e preserve o isolamento do laboratório.

O site principal tem API de gravação privada no Sites. O GitHub publica a aplicação e as ferramentas. O serviço /api/city exige uma publicação própria do Worker. Antes de mudanças de persistência, simule dois clientes com a mesma revisão e comprove que a segunda gravação desatualizada recebe 412. Use perfil descartável. Não teste sobre a cidade do proprietário.
