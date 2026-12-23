"""Geometria inteira do mapa de Little Big City 1.2.1."""

import argparse
import json


VIEWPORT = (800, 480)
MAPAS = {
    "principal": (66, 78),
    "alternativo": (40, 40),
}


def _div_java(valor, divisor):
    return valor // divisor if valor >= 0 else -(-valor // divisor)


def toque_para_tela(toque):
    x, y = toque
    return y, VIEWPORT[1] - x


def tela_para_toque(tela):
    x, y = tela
    return VIEWPORT[1] - y, x


def tela_para_mundo(tela, camera, meia_escala=False):
    escala = 2 if meia_escala else 1
    x, y = tela
    s, t = camera
    return (x + s) * escala, (y + t) * escala


def mundo_para_tela(mundo, camera, meia_escala=False):
    escala = 2 if meia_escala else 1
    x, y = mundo
    s, t = camera
    return _div_java(x, escala) - s, _div_java(y, escala) - t


def origem_iso(mapa="principal"):
    colunas, _ = MAPAS[mapa]
    return colunas * 48, 240 if mapa == "principal" else -48


def _inversa_iso(x_ponderado, y_ponderado, divisor):
    return (
        _div_java(y_ponderado + x_ponderado, divisor),
        _div_java(y_ponderado - x_ponderado, divisor),
    )


def mundo_para_tile(mundo, origem):
    x, y = mundo
    a, b = origem
    return _inversa_iso((x + 1 - a) * 24, (y - b) * 48, 2304)


def ancora_tile(tile, origem):
    i, j = tile
    a, b = origem
    return a + 48 * (i - j) - 48, b + 24 * (i + j) + 24


def centro_tile(tile, origem):
    x, y = ancora_tile(tile, origem)
    return x + 48, y


def toque_para_tile(toque, camera, origem, meia_escala=False):
    mundo = tela_para_mundo(toque_para_tela(toque), camera, meia_escala)
    return mundo_para_tile(mundo, origem)


def tile_para_toque(tile, camera, origem, meia_escala=False):
    tela = mundo_para_tela(centro_tile(tile, origem), camera, meia_escala)
    return tela_para_toque(tela)


def indice_tile(tile):
    i, j = tile
    return j * 66 + i if 0 <= i < 66 and 0 <= j < 66 else -1


def tela_para_lote(tela):
    x, y = tela
    i, j = _inversa_iso((x - 403) * 32, (y - 99) * 64, 4096)
    return (i, j) if 0 <= i < 4 and 0 <= j < 4 else None


def centro_lote(lote):
    i, j = lote
    return 403 + 64 * (i - j), 99 + 32 * (i + j) + 32


def limites_camera(mapa="principal", meia_escala=False):
    colunas, linhas = MAPAS[mapa]
    largura_tile, altura_tile = (48, 24) if meia_escala else (96, 48)
    return colunas * largura_tile - VIEWPORT[0], linhas * altura_tile - VIEWPORT[1]


def camera_inicial(mapa="principal"):
    max_x, max_y = limites_camera(mapa)
    return max_x >> 1, max_y >> 1


def mover_camera(camera, delta, mapa="principal", meia_escala=False):
    s, t = camera
    dx, dy = delta
    max_x, max_y = limites_camera(mapa, meia_escala)
    return min(max(s + dx, 0), max_x), min(max(t + dy, 0), max_y)


def arrastar_camera(camera, anterior, atual, mapa="principal", meia_escala=False):
    x0, y0 = toque_para_tela(anterior)
    x1, y1 = toque_para_tela(atual)
    return mover_camera(camera, (x0 - x1, y0 - y1), mapa, meia_escala)


def alternar_zoom(camera, meia_escala, mapa="principal"):
    """Calcula a câmera ao entrar na escala indicada, vindo da outra."""
    s, t = camera
    if meia_escala:
        alvo = ((s >> 1) - 200, (t >> 1) - 120)
    else:
        alvo = (2 * s + 400, 2 * t + 240)
    if alvo == camera:
        return alvo
    return mover_camera((0, 0), alvo, mapa, meia_escala)


def tile_sonda_arrasto(toque, camera, origem, meia_escala=False):
    """Tile que c.q usa para detectar mudança durante o arraste de objeto."""
    x, y = toque_para_tela(toque)
    s, _ = camera
    escala = 2 if meia_escala else 1
    return mundo_para_tile((x * escala + s, y * escala + s), origem)


def ancora_objeto(mundo, origem, tamanho):
    """Posição proposta por c.i(III) para um objeto de 1 a 4 tiles."""
    if not 1 <= tamanho <= 4:
        raise ValueError("tamanho deve ser de 1 a 4")
    x, y = ancora_tile(mundo_para_tile(mundo, origem), origem)
    return x - 48 * (tamanho - 1), y - (24 if tamanho % 2 == 0 else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapa", choices=MAPAS, default="principal")
    parser.add_argument("--camera", nargs=2, type=int, default=(0, 0), metavar=("S", "T"))
    parser.add_argument("--meia-escala", action="store_true")
    comandos = parser.add_subparsers(dest="comando", required=True)
    comandos.add_parser("toque", help="Converte um toque cru em tile").add_argument(
        "ponto", nargs=2, type=int, metavar=("X", "Y")
    )
    comandos.add_parser("tile", help="Projeta o centro de um tile").add_argument(
        "ponto", nargs=2, type=int, metavar=("I", "J")
    )
    comandos.add_parser("arrasto", help="Move a câmera entre dois toques crus").add_argument(
        "pontos", nargs=4, type=int, metavar=("X0", "Y0", "X1", "Y1")
    )
    args = parser.parse_args()
    origem = origem_iso(args.mapa)
    camera = tuple(args.camera)
    if args.comando == "toque":
        tela = toque_para_tela(args.ponto)
        mundo = tela_para_mundo(tela, camera, args.meia_escala)
        tile = mundo_para_tile(mundo, origem)
        resultado = {"tela": tela, "mundo": mundo, "tile": tile, "indice": indice_tile(tile)}
    elif args.comando == "tile":
        toque = tile_para_toque(args.ponto, camera, origem, args.meia_escala)
        resultado = {"toque": toque, "tela": toque_para_tela(toque)}
    else:
        anterior, atual = args.pontos[:2], args.pontos[2:]
        resultado = {
            "camera": arrastar_camera(camera, anterior, atual, args.mapa, args.meia_escala),
            "maximo": limites_camera(args.mapa, args.meia_escala),
        }
    print(json.dumps(resultado))


if __name__ == "__main__":
    main()
