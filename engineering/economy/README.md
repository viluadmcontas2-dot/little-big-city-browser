# Economia observável de Little Big City 1.2.1

`economia.py` é um módulo Python autônomo para conferir saldos, gastos, regeneração e recompensas. Usa apenas Python 3.10 ou superior. As funções recebem os valores por argumento e devolvem o resultado sem acessar arquivos. A moeda modelada é `A`, identificada por `UseCoin Fail`. A energia é `B`. Na interface Python, `None` representa energia inativa.

## Uso e teste local

Execute estes comandos na pasta `engineering/economy`.

```powershell
python -B -m unittest -v
python -B -c "import economia as e; print(e.saldo_inicial()); print(e.gastar_moedas(2000, 25)); print(e.regenerar_energia(24, 1, 120001, 0)); print(e.recompensa_missao(101, 112))"
```

O exemplo mostra, em ordem, `(2000, 25)`, `(True, 1975)`, `(25, 120001)` e `((50, 51), (100, 10, 1, 1))`. Para rodar somente os testes das funções use `python -B -m unittest -v test_economia.EconomiaTest`. A auditoria das tabelas roda quando `../../original/game.jar` está presente.

## Regras observadas

As linhas apontam para o Java recuperado pelo CFR. Os números indicados como bytecode são offsets dentro do método, reproduzíveis com `javap -p -c -classpath ../../original/game.jar j` e o mesmo comando para `p`, `d` ou `i`.

| Funções | Regra | Evidência |
| --- | --- | --- |
| `saldo_inicial`, `teto_energia` | A inicialização parte de 2.000 moedas e nível 1. Com energia ativa, começa cheia, em 25. O teto fica em 25 até o nível 11, sobe de 26 a 49 nos níveis 12 a 35 e fica em 50 a partir do nível 36. | [`j.N()`, linhas 3398–3408](../recovered/j.java#L3398), bytecode 456–503. [`j.E()`, linhas 598–613](../recovered/j.java#L598), recurso `9`, índice 11, coluna 1. |
| `ajustar_moedas`, `gastar_moedas` | Um ajuste soma a variação e fixa o saldo mínimo em zero. Um gasto superior ao saldo falha e preserva o saldo. Um gasto igual ao saldo termina em zero. | [`j.k(int)` e `j.l(int)`, linhas 4691–4712](../recovered/j.java#L4691), bytecode 0–22 e 0–5, 57–63, respectivamente. |
| `ajustar_energia`, `gastar_energia` | Energia ativa vai a zero se o ajuste deixaria saldo negativo. Uma adição limitada para no teto e preserva excedente anterior. O gasto de ação falha quando o saldo ativo é insuficiente e é aceito sem débito quando a energia está inativa. | [`j.b(int, boolean)` e `j.j(int)`, linhas 4665–4689](../recovered/j.java#L4665). [`i.f(int, int)`, linhas 1645–1648 e 1687–1698](../recovered/i.java#L1687), chamada do gasto fora do ramo especial. |
| `regenerar_energia` | Com energia ativa, o primeiro passo fixa o marco quando ele é `-1`. Depois, `T - cr > 120000` permite um ponto por intervalo vencido. No instante exato, o ponto ainda está pendente. Atingir o teto durante essa rotina redefine o marco para o tempo atual, inclusive se a energia já estava cheia quando o intervalo venceu. | [`j.J()`, linhas 3064–3078](../recovered/j.java#L3064), bytecode 67–166, com `ifle` no offset 105. [Avanço de `T`, linha 1550](../recovered/j.java#L1550). |
| `lotes_moedas`, `lotes_xp`, `recompensa_missao` | As colunas 27 e 28 da missão geram itens quando o valor é positivo. Moedas usam até cinco parcelas, com o resto na última. XP usa itens de 100, 10 e 1. Cada item de moeda credita seu valor quando resolvido pela rotina de itens. Se os 30 slots estiverem ocupados, o crédito ocorre na emissão da parcela. | [`p.d()`, linhas 394–409](../recovered/p.java#L394), bytecode 84–127. [`j.b(int, i)` e `j.c(int, i)`, linhas 4648–4663 e 4714–4732](../recovered/j.java#L4648). [`d.a(i, int, int, int, int)`, linhas 75–87 e `d.a(d)`, linhas 119–141](../recovered/d.java#L75). |
| `recompensa_producao_moedas` | No ramo monetário da produção, soma-se o valor-base a dois adicionais percentuais. Cada divisão inteira trunca em direção a zero antes da soma. O mesmo ramo também emite 1 XP. Os percentuais correspondem a `i.c` e `c.u.c[i.s][3]`. | [`i.f()`, caso 14, linhas 2175–2192](../recovered/i.java#L2175), bytecode 857–917. |
| `bonus_combo` | Índice interno `eL` negativo rende zero. Para os índices do jogo, o valor é `(3 × nível + nível % 2) × (eL + 1) × (eL + 2) / 4`. O valor entra diretamente no saldo ao encerrar o combo. | [`j.aI()`, linhas 7614–7622](../recovered/j.java#L7614). [`j.aF()`, linhas 7526–7532](../recovered/j.java#L7526). |
| `avancar_nivel` | Consome o limiar de XP para cada nível alcançado, até o nível 50. Havendo avanço, a energia ativa sobe ao teto do nível final se estiver abaixo dele. | [`j.Z()`, linhas 4915–4934](../recovered/j.java#L4915). [`j.E()`, linhas 598–613](../recovered/j.java#L598), recurso `9`, índice 10, coluna 1. |

O teste de evidência relê o manifesto e as 50 linhas de cada tabela no JAR. O recurso `9` traz os offsets em little-endian. O marcador 129 precede um bloco LZMA. O parser do jogo lê o cabeçalho de colunas e linhas, os tipos `01 04` e o marcador `48`. A auditoria compara inclusive a coluna identificadora de níveis de 1 a 50. [`j.bf()` e `j.ap(int)`](../recovered/j.java#L9652) · [`j.ao(int)`](../recovered/j.java#L9477) · [`e.a(String, int)`](../recovered/e.java#L10)

## Hipóteses e lacunas

- O relógio `T` pode se comportar de forma diferente do relógio de parede após fechar ou suspender o jogo. O módulo recebe `T` e o marco `cr` como entradas. O comportamento em pausa, suspensão e retorno ficou sem teste no MIDlet.
- A função de produção recebe o valor-base e os percentuais. Valores por prédio, condições completas para ativar o ramo e frequência de coleta ficaram sem auditoria. A função de missão também recebe os prêmios como dados, sem um catálogo de missões. A sequência visual e a disponibilidade dos slots de itens ficaram sem teste em emulador.
- O contrato usa saldos e custos não negativos, níveis de 1 a 50 e timestamps inteiros do jogo, com `-1` reservado para o marco inicial. `False` ou `None` indicam o estado inativo informado pelo chamador. Os ajustes de saldo e o cálculo de produção preservam o overflow de `int` Java. Estados corrompidos, parâmetros privados fora do domínio e estouro do relógio de 64 bits ficaram fora da validação.
- O recorte cobre moedas ordinárias, energia e XP ligado a recompensas e recarga. Compras, IAP, cheats, rede e pagamentos ficaram fora do levantamento e do código.
