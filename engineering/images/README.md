# Recursos de imagem `dataIGP`

`dataigp.py` extrai os 30 PNGs do recurso `dataIGP` no JAR Little Big City Java ME 1.2.1 fornecido e remonta o recurso a partir dos arquivos extraídos. Use Python 3.8 ou mais recente e execute os comandos na pasta `images`.

## Extraia e remonte o recurso

```powershell
python -X utf8 dataigp.py extrair ../../original/game.jar recursos
python -X utf8 dataigp.py remontar recursos dataIGP.remontado
```

Em `recursos`, cada `BB-II.png` usa os índices de bloco e de imagem a partir de zero. `00.bin` e `01.bin` contêm os blocos completos, e `02.bin` guarda os bytes depois do primeiro PNG do bloco 2. Mantenha os três `.bin` junto com os PNGs para remontar. Use nomes novos para a pasta e o arquivo de saída. `dataIGP.remontado` é o recurso avulso e o JAR é aberto em modo de leitura.

## Reproduza o teste byte a byte

```powershell
python -X utf8 dataigp.py testar ../../original/game.jar
```

O teste extrai os arquivos em uma pasta temporária dentro de `images`, remonta o recurso, remove a pasta e compara todos os bytes com os da entrada `dataIGP` obtida do JAR. A saída esperada inclui `OK | 30 PNGs | 57055 bytes idênticos` e o SHA-256 `f25b926ab7543d430c16594fbfa91e588aef800e9b77b544b31c41d8fcdc3ffa`.

## Formato confirmado

| Parte | Estrutura no arquivo fornecido |
| --- | --- |
| Cabeçalho | Um inteiro de 16 bits little-endian com a quantidade de offsets (10), seguido de 10 offsets de 32 bits little-endian. |
| Blocos | Os offsets são relativos ao fim do cabeçalho (byte 42). Cada par de offsets consecutivos delimita um bloco. O último indica o fim dos dados. |
| Imagens | Cada imagem ocupa um tamanho de 16 bits little-endian seguido dessa quantidade de bytes de PNG. O tamanho exclui os dois bytes do próprio campo. |
| Outros dados | Blocos 0 e 1 preservados integralmente (162 e 761 bytes). Os 524 bytes após o PNG do bloco 2 também são preservados integralmente, incluindo os campos que o Java lê antes da tabela `af`. |

Os blocos 2 a 8 têm, respectivamente, 1, 15, 3, 2, 4, 4 e 1 PNGs. A extração valida assinatura, `IHDR` inicial, limites e CRC dos chunks e `IEND` na posição final. A remontagem recalcula os tamanhos dos PNGs e os offsets dos blocos.

## Evidência no carregador Java

- [`b.java`, linhas 233–251](../recovered/b.java#L233-L251) lê a quantidade de offsets e a tabela de `/dataIGP`. [`b.java`, linhas 265–284](../recovered/b.java#L265-L284) calcula a extensão de cada bloco pela diferença entre dois offsets e busca `2 + 4 * ab + ac[n2]`.
- [`b.java`, linhas 287–302](../recovered/b.java#L287-L302) lê o tamanho little-endian, copia a imagem e entrega os bytes a `Image.createImage`. [`b.java`, linhas 1155–1176](../recovered/b.java#L1155-L1176) carrega a imagem inicial do bloco 2 e lê campos adicionais. [`b.java`, linhas 1179–1237](../recovered/b.java#L1179-L1237) mostra as chamadas de imagem para os blocos seguintes, incluindo variações de paleta e caminhos condicionais.

O Java veio do CFR e contém reconstruções aproximadas. Por exemplo, o trecho dos blocos 6 e 7 menciona `i6` fora do escopo aparente do laço. As quantidades acima são as que os comprimentos e PNGs válidos confirmam no JAR fornecido. A lista de quantidades na ferramenta é específica desta amostra.

A verificação cobre a estrutura do container e dos chunks PNG. A interpretação completa dos bytes preservados, a decodificação de pixels, as variantes de paleta em execução e outros containers `s*` ficaram fora do teste. O jogo e o recurso remontado não foram executados em emulador.
