# Little Big City 1.2.1 · missões e tutorial

O extrator gera JSON com 288 missões, seus objetivos e 30 etapas do tutorial. Cada registro aponta para a linha da tabela de origem, com índices iniciando em zero. Os nomes usados para os estados descrevem o papel observado no código.

## Reproduzir no PowerShell

A partir de engineering/missions/, com Python 3 e biblioteca padrão:

~~~powershell
python -B extrair.py
python -B -m unittest -v
~~~

A entrada padrão é ../../original/game.jar, resolvida a partir do script. A extração lê apenas o manifesto e o membro 9 do ZIP. O teste usa o JAR local. A saída inclui as linhas brutas, os critérios interpretados e os offsets para reinspeção.

| Conteúdo | Subbloco do membro 9 | Bytes no membro, fim exclusivo | Tabela descomprimida |
| --- | ---: | --- | --- |
| Missões | 1 | [1872, 5151) | 426 × 14, linha L em 23 + 54 × L |
| Tutorial | 2 | [5151, 5539) | 85 × 33, linha L em 42 + 130 × L |

O byte 0x81 marca a compressão. O restante de cada subbloco abre como LZMA-Alone. As tabelas têm dimensões little-endian nos bytes 4–7, tipos de coluna a partir do byte 8 e marcador H antes das linhas. Para os dois esquemas, tipo 2 é short assinado e tipo 4 é int assinado. O bytecode de e.class, método a(String,int), offsets 242–271, confirma as chamadas j.b:([BI)S e j.c:([BI)I. O mesmo trecho no CFR mostra casts por meio de um temporário char. [j.java:9477](../recovered/j.java#L9477) · [j.java:9652](../recovered/j.java#L9652) · [j.java:9736](../recovered/j.java#L9736) · [j.java:10092](../recovered/j.java#L10092) · [e.java:10](../recovered/e.java#L10)

## Tutorial

Uma cidade nova começa no nível 1 e chama aV(), que liga br, c.w e c.x. aM() começa em fk=0. aL() carrega as linhas na ordem até a primeira coluna negativa. A linha 30 tem -1 e encerra a leitura. [j.java:3398](../recovered/j.java#L3398) · [j.java:7746](../recovered/j.java#L7746) · [j.java:8267](../recovered/j.java#L8267)

Em cada linha, aN() zera fl e fm e limpa os eventos registrados. aO() faz fm=0 → 1. Em fm=1, bs[2]=0 ou 3 avança de imediato, bs[2]=1 espera r.b[0]==3 e bs[2]=2 exige j.p==bs[3]. aP() arma fm=2 e registra fo. Com am em {0,1} e S−fo ≥ 200 ms, fm chega a 3. fl=1 indica diálogo e fl=2 espera ação. aS() passa à próxima linha e repete. Na última, desliga br e libera as camadas do tutorial. [j.java:7778](../recovered/j.java#L7778) · [j.java:7846](../recovered/j.java#L7846) · [j.java:8027](../recovered/j.java#L8027)

| Linhas | Ordem das condições de saída em fm=3 |
| --- | --- |
| 0–6 | Diálogo 0 → câmera s ≤ fp → câmera s ≥ fp → diálogo 1 → câmera a até 2 unidades de (2688,1632) em ambos os eixos → ft=16 → diálogo 2 |
| 7–11 | Tuplas (2,28,10) → (2,27,1) → (7,27,11) → (7,27,27) → diálogo 3 |
| 12–21 | ft=10 → tupla (4,27,0) → ft=12 → ft=13 → ft=14 → diálogo 4 → ft=15 → diálogo 5 → ft=17 → diálogo 6 |
| 22–27 | Tuplas (2,28,10) → (2,27,1) → (7,27,10) → (7,27,27) → ft=10 → tupla (4,27,0) |
| 28–29 | Diálogo 7 → tupla (6,28,0) → fim |

Os alvos horizontais das linhas 1 e 2 são relativos ao s atual, com deltas −300 e +300. Nas linhas 8 e 23, a abertura depende de r.b[0]==3. Os índices de diálogo são bs[1], usados na seleção de texto. Para as tuplas, c(int,int,int) registra fs e aR() exige fr, bs[10]==fs[0], bs[15]==fs[1] e bs[16]==fs[2]. Os demais códigos da tabela acima comparam ft com bs[4]. [j.java:7865](../recovered/j.java#L7865) · [j.java:7961](../recovered/j.java#L7961) · [j.java:8199](../recovered/j.java#L8199) · [r.java:3223](../recovered/r.java#L3223)

Na **entrada da linha 28**, aP() chama aQ(). Em bs[9]=3, o par (0,0) acrescenta N[F]−E ao XP e o par (1,−1) liga cy e chama p.a(0, "First quest"). A missão de índice 0, ID 1, entra na fila antes de confirmar esse diálogo e antes do fim do tutorial. O nível 2 também pode enfileirar o mesmo ID pela regra normal. A guarda de estado 0 evita nova pré-ativação. [j.java:7846](../recovered/j.java#L7846) · [j.java:7924](../recovered/j.java#L7924) · [j.java:4642](../recovered/j.java#L4642) · [j.java:4915](../recovered/j.java#L4915) · [p.java:221](../recovered/p.java#L221) · [p.java:779](../recovered/p.java#L779)

## Missões

p.h() agrupa as linhas consecutivas pela quantidade indicada na abertura do grupo. Os IDs 1–288 correspondem aos índices 0–287 em p.a. As 138 linhas de continuação carregam ID zero. A coluna 2 é o código do requisito e a coluna 3 é o valor. O catálogo tem 98 requisitos de nível exato (1), 10 de população mínima (2) e 180 de confirmação de missão anterior (13). O requisito 2 é checado em p.f() quando j.f(int) atualiza positivamente a população com cy ligado. [p.java:22](../recovered/p.java#L22) · [p.java:394](../recovered/p.java#L394) · [p.java:779](../recovered/p.java#L779) · [p.java:832](../recovered/p.java#L832) · [j.java:4595](../recovered/j.java#L4595)

| Estado da missão, p.a[id−1][1] | Condição para a transição |
| --- | --- |
| 0 → 1, enfileirada | Requisito do catálogo atendido ou chamada explícita do tutorial. p.c(int) grava S & 0xFFFFFF e coloca o índice em g. |
| 1 → 2, disponível | p.b() roda com j.r==0. O primeiro índice ocupado de g precisa ter timestamp positivo e diferença mascarada estritamente maior que 500 ms. A lista h comporta 10 missões. |
| 2 → 4, ativa | Abrir a oferta chama p.f(int). Confirmar a oferta chama p.c() sem argumentos, zera contadores e grava 4. |
| 4 → 5, objetivos cumpridos | Cada subobjetivo atingido recebe estado 5. Todos devem estar completos. p.m() grava 5 se conseguir enfileirar em i, de 10 posições. |
| 5 → aviso de conclusão | p.b() exige j.r==0, j.am==0, j.q>5, timestamp positivo e diferença mascarada estritamente maior que 1000 ms. Exibe j.r=6. O estado da missão continua 5. |
| 5 → 6, confirmada | A ação de confirmar chama p.d(). Enfileira dependentes de tipo 13 ainda no estado 0 e chama os métodos de recompensa para valores positivos. |

Os limites de fila seguem as funções Java. g tem 100 posições. p.a(int[]) pega a primeira posição ocupada e a inserção usa o primeiro espaço livre. Os relógios acima usam S em milissegundos e, para missões, diferença direta dos 24 bits baixos. Ao carregar questsave, o código reconstitui listas pelos estados e reinicia timestamps de 1 e 5. tutorialsave persiste br, c.w e c.x. Com br restaurado como true, aM() volta a fk=0. [j.java:1538](../recovered/j.java#L1538) · [j.java:3006](../recovered/j.java#L3006) · [j.java:3358](../recovered/j.java#L3358) · [p.java:66](../recovered/p.java#L66) · [p.java:79](../recovered/p.java#L79) · [p.java:139](../recovered/p.java#L139) · [p.java:226](../recovered/p.java#L226) · [p.java:292](../recovered/p.java#L292) · [p.java:346](../recovered/p.java#L346) · [p.java:394](../recovered/p.java#L394) · [r.java:7044](../recovered/r.java#L7044) · [r.java:8847](../recovered/r.java#L8847) · [r.java:8945](../recovered/r.java#L8945)

A cadeia de confirmação começa em **1 → 2 → 288 → 3**. Os tipos 8 e 10 contam construções com i.l igual ao alvo. Os tipos 4 e 11 contam colheitas com i.l igual ao alvo na própria cidade. O contador só avança para objetivos ativos e ainda incompletos. [p.java:735](../recovered/p.java#L735) · [p.java:754](../recovered/p.java#L754) · [p.java:1025](../recovered/p.java#L1025)

| ID | Linha inicial | Objetivos |
| ---: | ---: | --- |
| 1 | 0 | Construir 2 do alvo 1 |
| 2 | 1 | Construir 1 do alvo 200 |
| 288 | 425 | Construir 1 do alvo 100 |
| 3 | 2 | Construir 2 do alvo 500 e colher 2 do alvo 501 (continuação na linha 3) |

Outras missões podem aparecer em paralelo. No nível 3, por exemplo, o catálogo enfileira os IDs 215 e 225. O requisito populacional do ID 226 é 170.

## Limites da verificação

A extração rodou sobre o JAR e a interpretação dos controles veio de inspeção estática do Java recuperado, com conferência do leitor de tabela no bytecode. A saída preserva códigos de alvo e diálogo. A tradução desses IDs para rótulos de tela, a origem de ft=14 e o comportamento de uma partida em emulador ficam sem verificação. A ferramenta cobre o formato observado nesses dois subblocos do JAR 1.2.1.

