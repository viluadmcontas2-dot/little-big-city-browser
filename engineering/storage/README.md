# Persistência RMS de Little Big City 1.2.1

O manifesto de `../../original/game.jar` identifica Little Big City, Gameloft SA, versão 1.2.1. A varredura das 19 classes encontrou referências diretas a `javax.microedition.rms.RecordStore` em `b`, `g` e `j`. As chamadas aos métodos RMS e aos wrappers da classe `j` no bytecode delimitam **18 nomes ou famílias de stores**. As linhas abaixo remetem aos trechos do CFR em `../recovered`. Os números identificados como PC são posições de instruções dentro de um método no `javap`. Os demais offsets são de bytes dentro do **payload** do registro, começando em zero.

## Inventário

`N` é o número decimal do slot concatenado ao nome, sem separador. O índice mantém três slots, numerados de 1 a 3.

| Store | Categoria e conteúdo | Base no CFR |
|---|---|---|
| `slotsave` | Índice global dos slots e flags de opções. | `j.java:3595–3688` |
| `gamesaveN` | Estado central da cidade em payload protegido. | `j.java:2963–2990` e `3522–3592` |
| `gamecheckN` | Metadado de validação do save. | `j.java:2991–2997` e `3334–3351` |
| `tutorialsaveN` | Três flags de tutorial do slot. | `j.java:3004–3011` e `3357–3372` |
| `extensionsaveN` | Grade 4 × 4 de expansões. | `c.java:259–270` e `295–304` |
| `10000buildingsaveN` | Edifícios da cidade do jogador. O ramo `az == 10000` grava em RMS. As outras cidades usam arrays em memória. | `c.java:877–988` e `j.java:3332–3356` |
| `buildingstoresaveN` | Edifícios armazenados. | `c.java:1152–1190` |
| `aifriendN` | Estado ligado aos amigos da IA. | `j.java:8619–8702` |
| `shopsaveN` | Flags do catálogo da loja. | `r.java:11038–11059` |
| `questsaveN` | Estado das missões. | `p.java:79–136` |
| `itemsaveN` | Matriz de dados dos itens. | `d.java:90–116` |
| `lang` | Preferência global de idioma. Escrita de `bA` identificada. O bytecode do JAR tem uma única referência ao literal `lang`, no ponto de escrita, e nenhuma chamada de leitura identificada para esse nome. | `j.java:3116–3130` |
| `rmsSMS`, `rmsCode`, `rmsPackageId`, `rmsAvailableProfiles`, `rmsRedeemUnlocked` | Estado auxiliar do subsistema PaySMS. Os nomes vêm de `g.c[]` e os registros armazenam strings. | `g.java:47`, `352–362`, `995–1087` e `n.java:40–78` |
| `igp19` | Store auxiliar do IGP. Abre com `create=false`, tenta `create=true` em caso de exceção e fecha. O fluxo observado só abre/cria e fecha. | `b.java:902–919` |

## Caminho de gravação e leitura

- **RMS do jogo.** `j.a(String, byte[])` repassa o array inteiro, abre ou cria o store e chama `setRecord(1, dados, 0, comprimento)` se houver registros, ou `addRecord(dados, 0, comprimento)` em store vazio. `j.c(String)` abre ou cria, chama `getRecord(1)` se houver registros e devolve os bytes ou `null`. Ambos fecham o store por `j.bk()`. CFR `j.java:10509–10569`. No bytecode, a leitura em `j.b(String, byte[])` usa PC 19 e a escrita em `j.a(String, byte[], int, int, byte[])` usa PC 20 ou 32.
- **Save.** `j.f(int, boolean)` grava o estado central e o metadado separado, chama os escritores dos componentes e depois `j.f()` atualiza `slotsave`. Na carga, `j.N()` consulta o índice por `j.P()`, verifica `gamecheckN`, chama `j.X(int)` para o estado central e carrega os componentes. O conteúdo protegido entra e sai pelo mesmo wrapper RMS. CFR `j.java:2952–3021` e `3325–3383`. No bytecode, `j.f(int, boolean)` envia `gamesaveN` no PC 355, `gamecheckN` no PC 429 e `tutorialsaveN` no PC 559. `j.N()` lê o metadado no PC 182, chama `X` no PC 225 e lê o tutorial no PC 272.
- **PaySMS.** `g.a(String, String)` grava `String.getBytes()` e `g.l(String)` lê o registro 1 com `new String(byte[])`. A conversão usa a codificação padrão do runtime. CFR `g.java:995–1042`. O leitor desta pasta trabalha com formatos binários do jogo e com `lang`.

## Offsets dos três formatos do leitor

Os inteiros multibyte usam little-endian. Os helpers `j.a(byte[], int, int)` e `j.a(byte[], int, long)` escrevem o byte menos significativo primeiro. `j.c(byte[], int)` e `j.d(byte[], int)` remontam os valores na mesma ordem. Essa ordem aparece nos deslocamentos por múltiplos de oito no bytecode e em `j.java:10057–10102`.

| Payload | Tamanho | Offset decimal | Campo |
|---|---:|---|---|
| `slotsave` | 34 | 0, 1, 2, 3 | `bp`, `bq`, `aq` e `L` gravado, respectivamente. As flags saem como 0 ou 1. O valor de `L` é gravado como byte Java com sinal. |
| `slotsave` | 34 | Bases 4, 14, 24 | Um bloco por slot. Em relação à base, `+0` é a flag `ar[]` de existência, `+1` é o nível `as[]` (byte com sinal) e `+2..+9` é o tempo de execução bruto `cK[]` (long de 64 bits com sinal). |
| `tutorialsaveN` | 3 | 0, 1, 2 | Flags `br`, `c.w` e `c.x`, respectivamente. Na leitura Java, verdadeiro equivale ao byte igual a 1. |
| `lang` | 4 | 0–3 | ID numérico `bA`, int de 32 bits com sinal. Formato confirmado pelo escritor. |

Em `slotsave`, `j.f()` aloca 34 bytes no PC 22 e grava os três blocos de 10 bytes a partir do offset 4. No leitor do jogo, `j.P()` pula os offsets 0 e 1 (PC 61 e 64), lê `aq` no offset 2 e só adota o slot gravado quando `L` em memória está fora de 1–3 (PC 283–297). Por isso o JSON mostra `slot_gravado`. Em `tutorialsaveN`, os PC 289, 310 e 331 de `j.N()` mostram os três offsets. Para `lang`, `j.c(int)` aloca quatro bytes no PC 81 e chama o escritor de int no PC 90.

## Offsets dos demais componentes

Os layouts abaixo registram o que os trechos de escrita e leitura mostram. A ferramenta cobre os três formatos fixos da seção anterior.

| Payload | Layout observado no CFR |
|---|---|
| `gamecheckN` | 5 bytes. Offset 0–3 contém a constante `120116` em i32, e 4 contém o byte de validação `cB`. `j.N()` confere a constante antes de chamar o leitor do estado central. |
| `extensionsaveN` | 16 bytes. A célula `v[linha][coluna]` fica em `4 × linha + coluna`. |
| `10000buildingsaveN` | Comprimento variável. O primeiro edifício começa no offset 0. Cada entrada começa com três i16 consecutivos em offsets relativos 0, 2 e 4. Os campos seguintes dependem de condições do tipo de edifício. |
| `buildingstoresaveN` | Offset 0 é o marcador. O escritor de limpeza grava um payload de um byte com valor 0. Na gravação normal, o marcador vale 1, a contagem i16 fica em 1–2 e a entrada `i` começa em `3 + 3 × i` (ID i16 e uma flag de um byte). |
| `aifriendN` | 593 bytes. `bt` no offset 0, 16 blocos de 18 bytes em `1 + 18 × i`, `bu` no 289, `fQ` i32 nos 290–293, `bv` i16 nos 294–295 e 99 blocos de 3 bytes a partir do 296. As dimensões de `fN` e `bw` aparecem em `j.java:9279` e `9285`. |
| `shopsaveN` | Uma flag por byte a partir do offset 0. A quantidade `r.ar` é definida pelo catálogo (`r.java:235`). |
| `questsaveN` | 3.173 bytes. `f` i32 em 0–3. Cada uma das 288 entradas começa em `4 + 11 × i`, com sete bytes e um i32 no offset relativo 7. A flag final fica em 3172. |
| `itemsaveN` | 120 bytes. Cada um dos 15 registros tem quatro i16. O campo `coluna` da linha `i` começa em `8 × i + 2 × coluna`. |

## Uso e reprodução

Execute em `engineering/storage` com Python 3. A entrada da ferramenta é um arquivo contendo somente os bytes do registro RMS, como os devolvidos por `getRecord(1)`. Escolha o tipo explicitamente. Para a família `tutorialsaveN`, use o tipo `tutorialsave`. A ferramenta lê em modo binário, exige o comprimento exato do escritor e imprime JSON em stdout. Comprimento incompatível ou erro de arquivo retorna código 2.

```powershell
python -B .\ler_rms.py --help
python -B .\ler_rms.py slotsave .\payload-sintetico.bin
python -B -m unittest -v test_ler_rms
```

`payload-sintetico.bin` é um nome de exemplo. O teste cria seu próprio arquivo temporário dentro de `storage`, executa a CLI, confere os bytes antes e depois e remove a fixture. Os cinco testes cobrem os três layouts, tamanhos incorretos, sinal, ordem de bytes e entrada intacta após sucesso e rejeição.

Para conferir o bytecode localmente com o JDK já instalado:

```powershell
javap -classpath ../../original/game.jar -c -p b g j |
    Select-String 'openRecordStore|RecordStore\.(getRecord|setRecord|addRecord)|String (igp19|lang|slotsave|gamecheck|tutorialsave)'
```

O CFR 0.152 gera tipos e fluxos aproximados em alguns pontos, especialmente em `j.N()`. Os offsets do leitor e as chamadas RMS foram conferidos por `javap`. A auditoria foi estática e os testes usaram dados sintéticos. Ficaram sem verificar o contêiner físico de RMS de cada runtime, a execução em emulador, os significados de campos ofuscados sem rótulo e a leitura do payload protegido de `gamesaveN`.
