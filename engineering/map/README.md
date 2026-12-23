# Mapa isométrico de Little Big City 1.2.1

Use `mapa_iso.py` para converter coordenadas de toque, câmera e tiles e simular um passo de arraste. A ferramenta roda com a biblioteca padrão do Python 3 e usa dimensões extraídas do JAR 1.2.1. A execução precisa apenas dos arquivos desta pasta.

## Consulte um toque, um tile ou um arraste

Na pasta `engineering/map`, rode os comandos abaixo.

```powershell
python -B mapa_iso.py --camera 3000 800 toque 248 552
python -B mapa_iso.py --camera 1500 400 --meia-escala tile 20 12
python -B mapa_iso.py --camera 100 200 arrasto 240 50 250 60
python -B -m unittest -v
```

1. O toque `(248, 552)` chega à tela lógica em `(552, 232)` e ao mundo em `(3552, 1032)`. O resultado é o tile `(20, 12)`, índice `812`.
2. Em meia escala, o centro desse tile aparece na tela lógica em `(276, 116)`, que corresponde ao toque cru `(364, 276)`.
3. O arraste move a câmera para `(90, 210)`, com máximo `(5536, 3264)`.
4. A suíte verifica a ida e volta dos 4.356 centros lógicos em ambos os mapas e escalas, além de bordas, índices, câmera, zoom e âncoras.

`--mapa alternativo` seleciona a geometria da outra cidade. A CLI parte da câmera `(0, 0)` quando você omite `--camera`. Para obter a posição centralizada usada por `j.aa()`, chame `camera_inicial()` no módulo. Os comandos de projeção aceitam pontos fora da área visível para facilitar o diagnóstico.

## Transformações e arredondamento

| Etapa | Regra |
| --- | --- |
| Toque cru `(px, py)` → tela lógica | `(py, 480 - px)`. A inversa usa `(480 - y, x)`. |
| Tela lógica `(x, y)` → mundo | `((x+s)*e, (y+t)*e)`, com câmera `(s,t)` e fator `e=1` em escala normal ou `e=2` em meia escala. |
| Mundo `(X, Y)` → tela | `(trunc(X/e)-s, trunc(Y/e)-t)`, seguindo as rotinas de desenho com divisão inteira. |
| Mundo → tile `(i, j)` | Calcule `A=24*(X+1-aB)` e `B=48*(Y-aC)`. Então `i=trunc((B+A)/2304)` e `j=trunc((B-A)/2304)`. |
| Tile → âncora de desenho | `(aB+48*(i-j)-48, aC+24*(i+j)+24)`. |
| Tile → ponto de toque | Projete o centro do losango, deslocado 48 px à direita da âncora no mundo. |

O Java trunca a divisão inteira em direção a zero. Por isso, coordenadas logo antes da origem podem cair no índice zero. Preserve o ajuste `X+1` na seleção. No mapa principal, o mundo `(3214, 264)` seleciona `(0, 0)` e `(3215, 264)` seleciona `(1, 0)`. A rotação usa 480 diretamente. Em meia escala, um ponto de mundo com coordenada ímpar pode perder um pixel ao voltar da tela. Os centros e as âncoras são pares nas duas origens medidas.

## Limites e movimento

| Mapa | Cabeçalho gráfico | Origem `(aB, aC)` | Máximo da câmera normal | Máximo da câmera em meia escala |
| --- | ---: | ---: | ---: | ---: |
| Principal, ID 10000 | 66×78 | (3168, 240) | (5536, 3264) | (2368, 1392) |
| Alternativo | 40×40 | (1920, -48) | (3040, 1440) | (1120, 480) |

- A câmera fica entre zero e o máximo inclusivo de cada eixo. O Java subtrai o visor de 800×480 da extensão gráfica projetada, com tiles de 96×48 ou 48×24. Em um passo de arraste da câmera, some o toque lógico anterior menos o atual. O delta da câmera fica em pixels de tela nas duas escalas.
- Ao entrar em meia escala, o alvo é `((s >> 1)-200, (t >> 1)-120)`. Ao voltar, é `(2*s+400, 2*t+240)`. O jogo aplica os limites na escala de destino. O deslocamento negativo antes de limitar e o arredondamento de coordenadas ímpares podem impedir que o zoom preserve o centro exatamente.
- A grade de indexação aceita `0 <= i,j < 66` e retorna `j*66+i`. `indice_tile()` devolve `-1` fora dela. Um índice válido indica que cabe na grade lógica. Ocupação, terreno e construção dependem de verificações adicionais.
- Ao mover um objeto, `tile_sonda_arrasto()` reproduz `c.q`, que usa `(e*x+s, e*y+s)` para testar mudança de tile. O alvo da posição em `c.f` usa `(e*(x+s), e*(y+t))`. Passe esse alvo de mundo a `ancora_objeto()` para calcular a posição candidata. Para tamanhos de 1 a 4, os deslocamentos sobre a âncora são `(0,0)`, `(-48,-24)`, `(-96,0)` e `(-144,-24)`.
- A expansão usa outra grade de 4×4 em tela lógica, com origem `(403,99)` e passos diagonais de 64×32. Você pode consultar `tela_para_lote()` e `centro_lote()` para essa geometria. Os limites são aplicados depois do truncamento.

## Evidência local

| Comportamento | Trecho do Java recuperado pelo CFR |
| --- | --- |
| Captura, rotação e toque anterior | [Eventos de ponteiro](../recovered/j.java#L1463), [rotação em j.bm](../recovered/j.java#L11224) e [j.bl](../recovered/j.java#L11201). O visor consta em [j.java, linhas 9038–9043](../recovered/j.java#L9038). |
| Câmera, dimensões e zoom | [j.U e j.L](../recovered/j.java#L3219), [j.a(II)](../recovered/j.java#L3842), [j.aa e j.d(Z)](../recovered/j.java#L5187) e [leitura do cabeçalho em l.a](../recovered/l.java#L876). |
| Origem, projeção e indexação | [Construtor de c](../recovered/c.java#L306), [desenho, c.i/j/k/l e c.z](../recovered/c.java#L3163). |
| Sonda, arraste e encaixe de objetos | [c.q](../recovered/c.java#L1492), [c.a/b com objeto](../recovered/c.java#L1601), [c.f](../recovered/c.java#L1653) e [c.i(III)](../recovered/c.java#L2560). |
| Expansão | [Seleção de lote](../recovered/j.java#L1967) e [desenho da grade e âncora do lote](../recovered/j.java#L3918). |

O CFR aproxima os nomes locais, tipos e blocos de controle. A inspeção por `javap -classpath ../../original/game.jar -p -c c` confirmou `iinc` e `idiv` em `c.i/j`, os deslocamentos de âncora em `c.k/l` e `c.i(III)`, os limites de `c.z` e as quatro leituras de `j.s` em `c.q`. Para `j`, o mesmo comando confirmou a rotação em `bm`, o limite da câmera em `a(II)` e os deslocamentos de zoom em `d(Z)`.

Para conferir as dimensões no Windows, rode este trecho em PowerShell na mesma pasta. Ele lê só os quatro bytes descompactados de cada cabeçalho identificado por `j.U`.

```powershell
@'
import lzma
import struct
import zipfile

with zipfile.ZipFile("../../original/game.jar") as jar:
    data = jar.read("6")
count, parts = struct.unpack_from("<HH", data)
offsets = struct.unpack_from(f"<{count + 1}I", data, 4 + 2 * parts)
for entry in (1, 3):
    start, end = offsets[entry:entry + 2]
    assert data[start] >= 127
    header = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE).decompress(
        data[start + 1:end], max_length=4
    )
    print(entry, header.hex(" "), struct.unpack("<hh", header))
'@ | python -B -
```

A entrada 1 retorna `42 00 4e 00` e a entrada 3 retorna `28 00 28 00`.

## O que falta verificar

A validação cobre o bytecode localizado, os cabeçalhos e a geometria inteira. Falta observar o fluxo de toque e arraste em um emulador Java ME ou aparelho, incluindo o tratamento de bordas físicas, o despacho por estado e a cadência de eventos. A simulação recebe um segmento de arraste já destinado à câmera. As regras de ocupação, permissões de construção, colisões e movimentação de tráfego ficam fora do modelo. As funções assumem coordenadas de jogo, dentro da faixa em que as operações Java de 32 bits não transbordam.
