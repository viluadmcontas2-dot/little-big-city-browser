# Little Big City · Browser

[**Jogar**](https://viluadmcontas2-dot.github.io/little-big-city-browser/) · [Versão no ar e inventário](https://viluadmcontas2-dot.github.io/little-big-city-browser/version.json) · [Publicações](https://github.com/viluadmcontas2-dot/little-big-city-browser/actions)

Edição web do JAR 1.2.1, Gameloft. O navegador executa Java ME via WebAssembly com j2me-web 0.1.0. Abra no Chrome com WebGPU e use em paisagem. Toque, clique e arraste. O áudio pode aguardar o primeiro gesto. O armazenamento é local ao navegador e ao domínio.

## Desenvolvimento

Com Python 3.10+ na raiz, execute

```sh
python tools/build.py
python -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Acesse http://127.0.0.1:8080/. O build é local, sem instalação de pacotes. A pasta dist é descartável.

| Área | Onde editar |
| --- | --- |
| Tela, toque, áudio, escala e início | web/ |
| Motor JS e WebAssembly | vendor/runtime/dist/ |
| Referência do motor | [Fontes upstream](https://github.com/fnknzzz/j2me-web/tree/2430e594fabdba077a45b3ff98b5314c2ff24d46) |
| Arquivo de referência | original/game.jar |
| Substituições opcionais de recursos ou bytecode | overrides/ |
| Build e integridade | tools/build.py |
| Publicação | .github/workflows/pages.yml |

## Fluxo de edição

Qualquer pessoa pode fazer um fork e propor um pull request. A integração em main exige permissão de escrita. GitHub Actions valida o pacote e a sintaxe JS. A publicação via Pages ocorre após aprovação dos testes em main. Confira o campo commit de version.json e compare com o SHA do GitHub. Para reverter, reverta o commit em main e aguarde a republicação.

Há 55 entradas no pacote, inclusive 19 classes ofuscadas. Consulte version.json para nomes exatos, tamanhos e hashes. Para trocar o ícone, por exemplo, salve um PNG compatível em overrides/icon.png. Excluir a substituição restaura o original. A substituição de classes exige bytecode Java ME compatível. Os pacotes binários internos ainda precisam de decodificação para edição individual de sprites. Economia, missões, IA e saves continuam no bytecode. Não há compilação integral a partir de Java recuperado.

## Origem

O pacote npm j2me-web 0.1.0 tem SHA-256 0f13b13093e7324a6e898c8364ced190b70590cf0c55b651430c6feb2fcd049d. A escala interna do apresentador foi fixada em 1. Veja docs/ para avisos do motor. O jogo e os recursos pertencem a seus respectivos titulares. Nenhuma licença do motor se estende ao conteúdo do jogo.

### Inspecionar e testar uma alteração

Execute `python tools/extract.py` para abrir as 55 entradas em `work/reference/`. Essa pasta é ignorada pelo Git. Copie somente a entrada a alterar para o mesmo caminho em `overrides/`. Execute `python tools/test_build.py` para validar o mecanismo em uma cópia descartável, depois `python tools/build.py` para conferir a edição real. O teste automático verifica isolamento, restauração e rejeição de nomes inválidos. A qualidade visual e o comportamento dentro do jogo continuam exigindo teste no navegador.

## Laboratório

[Configurar uma cidade](https://little-big-city-browser.workspace-de-7046.chatgpt.site/lab.html) controla os três recursos iniciais. O modo padrão continua carregando o JAR intacto. No laboratório, apenas os operandos de três instruções em j.N()V mudam em memória. A edição exige o hash esperado de j.class. Atualize o mapa de offsets e o teste se substituir essa classe. Saldos só se aplicam a novas cidades. Uma combinação já usada pode restaurar progresso. Renderização 2× altera a superfície WebGPU, mantendo a geometria e os desenhos originais. Requer mais GPU.

Execute também `node tools/test_lab.mjs` com Node 22 ou superior após o build.

## Uma cidade por conta

[Minha cidade](https://little-big-city-browser.workspace-de-7046.chatgpt.site/?city=1) usa a identidade do ChatGPT no Sites. Use a mesma conta nos dois aparelhos. Ao trocar de aparelho, pressione **Salvar cidade**, aguarde a hora de confirmação e abra a página no outro dispositivo. Só a última gravação aceita fica disponível. Se houver divergência, prevalece a primeira gravação aceita pelo servidor. A sessão antiga precisa recarregar e perde alterações locais ainda não salvas. Não é uma sessão multiplayer.

O salvamento automático verifica alterações por toque ou tecla a cada 90 segundos e espera repouso. Não dependa do fechamento da aba para salvar. A cidade local antiga e os testes do laboratório são independentes. O estado da VM contém a sessão completa e depende da versão do motor. Não trocar o motor ou o JAR sem testar migração. O serviço do Sites encaminha a versão pública e mantém a API privada /api/city, com chave por usuário, gravação condicional e teto de 12 MiB. Mudanças de frontend usam Pages. Alterações da API e do armazenamento exigem publicação no Sites.

## Recursos do jogo

- [Ateliê de sprites](https://little-big-city-browser.workspace-de-7046.chatgpt.site/atlas.html) permite inspecionar módulos, paletas e baixar imagens em 1× e 2×.
- [Engenharia](engineering/README.md) descreve a montagem verificável, os extratores e as limitações.
- Execute `python engineering/catalogue.py` depois do build para gerar o ateliê local. A publicação automática já faz isso.
