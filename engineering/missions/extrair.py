"""Extrai as tabelas de missões e tutorial do JAR Little Big City 1.2.1."""
import argparse
import json
import lzma
import struct
import zipfile
from itertools import takewhile
from pathlib import Path

JAR = Path(__file__).resolve().parents[2] / "original" / "game.jar"


def tabela(pacote, bloco):
    # j.java:9652–9678, 9736–9756, 9477–9494. Pacote de um segmento.
    total, segmentos, primeiro = struct.unpack_from("<3H", pacote)
    if (segmentos, primeiro) != (1, 0) or not 0 <= bloco < total:
        raise ValueError("Cabeçalho ou índice de subbloco incompatível")
    inicio, fim = struct.unpack_from("<2I", pacote, 6 + 4 * bloco)
    if not 6 + 4 * (total + 1) <= inicio < fim <= len(pacote):
        raise ValueError("Offsets inválidos no membro 9")
    if pacote[inicio] != 129:
        raise ValueError("Esperado marcador 0x81 de tabela comprimida")
    dados = lzma.decompress(pacote[inicio + 1:fim], format=lzma.FORMAT_ALONE)

    # e.java:10–76. Somente os dois tipos que aparecem nestas tabelas.
    colunas, quantidade = struct.unpack_from("<2H", dados, 4)
    tipos = dados[8:8 + colunas]
    if not tipos or set(tipos) - {2, 4}:
        raise ValueError("Tipos de coluna incompatíveis")
    cabecalho = 8 + colunas
    linha = struct.Struct("<" + "".join("h" if tipo == 2 else "i" for tipo in tipos))
    if dados[cabecalho:cabecalho + 1] != b"H" or len(dados) != cabecalho + 1 + quantidade * linha.size:
        raise ValueError("Cabeçalho ou tamanho de tabela incompatível")

    metadados = {"membro": "9", "subbloco": bloco, "bytes": [inicio, fim],
                 "descomprimido_bytes": len(dados), "linhas": quantidade,
                 "colunas": colunas, "primeira_linha_offset": cabecalho + 1,
                 "bytes_por_linha": linha.size}
    return metadados, list(linha.iter_unpack(dados[cabecalho + 1:]))


def missoes(linhas):
    # p.java:22–63, 394–409, 779–789, 832–841.
    resultado = []
    pos = 0
    while pos < len(linhas):
        linha = linhas[pos]
        identificador, quantidade, tipo, valor = linha[:4]
        if identificador == 0 or not 1 <= quantidade <= 3 or pos + quantidade > len(linhas):
            raise ValueError(f"Grupo de missão inválido na linha {pos}")
        grupo = linhas[pos:pos + quantidade]
        if any(item[0] != 0 for item in grupo[1:]):
            raise ValueError(f"Continuação de missão inválida na linha {pos}")
        resultado.append({
            "id": identificador,
            "indice_p": len(resultado),
            "linha": pos,
            "requisito": {"codigo": tipo, "valor": valor, "evento":
                          {1: "nivel_exato", 2: "populacao_minima", 13: "confirmar_missao"}.get(tipo)},
            "objetivos": [{"linha": pos + i, "tipo": item[4], "quantidade": item[5],
                           "coluna_6": item[6], "alvo": item[7], "coluna_8": item[8]}
                          for i, item in enumerate(grupo)],
            "linhas_brutas": grupo,
        })
        pos += quantidade
    return resultado


def etapas(linhas):
    # j.java:7746–7758, 7798–7835, 7924–7954, 7961–8023, 8199–8230.
    coordenadas = {1: "t <= fq", 2: "t >= fq", 3: "s <= fp", 4: "s >= fp",
                   5: "abs(s - fp) <= 2 e abs(t - fq) <= 2"}
    resultado = []
    for indice, linha in enumerate(takewhile(lambda item: item[0] >= 0, linhas)):
        modo, dialogo, entrada, valor, gatilho = linha[:5]
        abre = {0: "imediata", 1: "r.b[0] == 3", 2: f"j.p == {valor}", 3: "imediata"}[entrada]
        if modo == 0:
            avanca = {"evento": "callback_dialogo", "indice_texto": dialogo}
        elif gatilho in coordenadas:
            avanca = {"evento": "camera", "condicao": coordenadas[gatilho]}
        elif gatilho in (6, 7, 8, 9, 11, 18):
            avanca = {"evento": "callback_tupla", "valores": [linha[10], *linha[15:17]]}
        else:
            avanca = {"evento": "codigo_ft", "valor": gatilho}
        efeitos = []
        if linha[9] == 3:
            for comando, argumento in zip(linha[15::2], linha[16::2]):
                if comando < 0:
                    break
                efeitos.append({"comando": comando, "argumento": argumento})
        resultado.append({"linha": indice, "entrada": abre, "avanca": avanca,
                          "efeitos_aQ_caso_3": efeitos, "bruta": linha})
    return resultado


def extrair(caminho=JAR):
    with zipfile.ZipFile(caminho) as arquivo:
        manifesto = arquivo.read("META-INF/MANIFEST.MF").decode("ascii").splitlines()
        if "MIDlet-Name: Little Big City" not in manifesto or "MIDlet-Version: 1.2.1" not in manifesto:
            raise ValueError("Esperado Little Big City 1.2.1 no manifesto")
        pacote = arquivo.read("9")
    fonte_missoes, linhas_missoes = tabela(pacote, 1)
    fonte_tutorial, linhas_tutorial = tabela(pacote, 2)
    if (fonte_missoes["colunas"], fonte_tutorial["colunas"]) != (14, 33):
        raise ValueError("Número inesperado de colunas")
    tutorial = etapas(linhas_tutorial)
    if len(tutorial) == len(linhas_tutorial):
        raise ValueError("Sentinela do tutorial ausente")
    return {"versao": "1.2.1", "fonte_missoes": fonte_missoes,
            "fonte_tutorial": fonte_tutorial, "sentinela_tutorial": len(tutorial),
            "tutorial": tutorial, "missoes": missoes(linhas_missoes)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", nargs="?", type=Path, default=JAR)
    args = parser.parse_args()
    try:
        relatorio = extrair(args.jar)
    except (OSError, KeyError, ValueError, lzma.LZMAError, struct.error, zipfile.BadZipFile) as erro:
        parser.exit(1, f"Falha na extração: {erro}\n")
    print(json.dumps(relatorio, indent=2, ensure_ascii=True))

