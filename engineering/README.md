# Engenharia da edição Java ME 1.2.1

A referência binária é original/game.jar. Não misture achados de outros APKs. O prefixo dos métodos abaixo é o nome da classe ofuscada.

## Reproduzir na raiz

    python tools/build.py
    python engineering/catalogue.py
    python engineering/bytecode.py

Os dois primeiros comandos só precisam da biblioteca padrão. O terceiro baixa a revisão 7022dbec do Krakatau de Storyyeller, verifica o SHA-256 e prepara work/code. Foi testado com Python 3.12. O código dessa ferramenta fica em work e mantém a licença GPL do autor.

- assembly contém a representação editável com constantes numeradas. Sem modificações, a comparação byte a byte de todas as 19 classes precisa passar.
- readable contém as mesmas instruções com nomes resolvidos. methods.json aponta a classe, a assinatura e a linha para cada uma das 1.046 declarações.
- Para experimentar, modifique uma cópia em assembly, execute `python engineering/bytecode.py assemble`, confira o diff binário e copie só a classe intencionalmente modificada de work/code/classes para overrides. Refaça o build e os testes. Alterar comprimentos e tipos pode exigir correções nas tabelas de verificação da VM.
- O Java decompilado pelo CFR 0.152 é auxiliar. Referências a linhas Java nos relatórios usam a saída desse decompilador. O relatório dele apontou 20 métodos problemáticos. Vineflower 1.11.2 não estruturou m.a(Graphics,String,int,int,int,boolean). Use a montagem como autoridade. Não há equivalência de compilação Java demonstrada.

## Mapa das ferramentas

| Pasta ou arquivo | Responsabilidade | Evidência |
| --- | --- | --- |
| packs.py | Separação e remontagem de arquivos segmentados | Tabelas de offsets e carga em j.ap, j.ao e j.bf |
| sprites.py | Paletas, quadros, animações e módulos | Leitor m.a([BI)V, formatos ARGB4444 e ARGB8888 |
| catalogue.py | Índice de sprites, exportação das tabelas e missões | 296 conjuntos, 1.751 imagens indexadas, 169 módulos sem bitmap no segmento |
| missions | Tutorial e dependências das missões | 30 etapas e 288 missões extraídas de duas tabelas |
| economy | Regras parciais de saldo, gastos e regeneração | Simulação externa em Python e testes |
| map | Conversão toque, câmera e coordenadas isométricas | Testes de geometria e limites |
| storage | Layout de registros RMS observáveis | Teste com amostras sintéticas, independente da cidade online |
| images | Extrair e remontar os PNGs de dataIGP | 30 PNGs em 57.055 bytes |

O jogo ainda executa o bytecode, inclusive nas áreas modeladas em Python. As ferramentas de inspeção não são uma reimplementação das regras. A tabela 0 do membro 9 tem 115 linhas de 37 campos. c.f() usa a coluna de índice 4 como identificador. Separe IDs internos de índices de linha. A tabela 12 é outro formato e não é interpretada como tabela numérica.

## Critério de evolução

Preferir testes pequenos e reversíveis. Confirme resultados no jogo com o mesmo estado inicial. Não mudar o comportamento de uma versão que já tenha cidades na nuvem sem demonstrar leitura, migração e recuperação. O filtro Scale2x age na apresentação, preserva a paleta e não inventa detalhes. Compare textos, tiles, diagonais e movimento com o filtro desligado. Avalie custo por quadro antes de mudar o padrão.
