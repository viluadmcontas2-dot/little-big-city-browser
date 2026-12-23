"""Le registros RMS brutos de Little Big City 1.2.1, sem gravar arquivos."""

import argparse
import json
import struct
from pathlib import Path


TAMANHOS = {"slotsave": 34, "tutorialsave": 3, "lang": 4}


def decodificar(tipo, dados):
    esperado = TAMANHOS[tipo]
    if len(dados) != esperado:
        raise ValueError(f"{tipo}: esperados {esperado} bytes no payload")

    if tipo == "lang":
        return {"bA": struct.unpack("<i", dados)[0]}

    if tipo == "tutorialsave":
        return {"br": dados[0] == 1, "c.w": dados[1] == 1, "c.x": dados[2] == 1}

    bp, bq, aq, slot = struct.unpack_from("<BBBb", dados)
    slots = []
    for numero, (existe, nivel, tempo) in enumerate(
        struct.iter_unpack("<Bbq", dados[4:]), start=1
    ):
        slots.append(
            {"slot": numero, "existe": existe == 1, "nivel": nivel, "tempo_execucao_bruto": tempo}
        )
    return {
        "bp": bp == 1,
        "bq": bq == 1,
        "aq": aq == 1,
        "slot_gravado": slot,
        "slots": slots,
    }


def main():
    parser = argparse.ArgumentParser(description="Lê o payload bruto de um registro RMS de LBC 1.2.1.")
    parser.add_argument("tipo", choices=TAMANHOS)
    parser.add_argument("payload", type=Path)
    args = parser.parse_args()

    try:
        with args.payload.open("rb") as arquivo:
            dados = arquivo.read(TAMANHOS[args.tipo] + 1)
        resultado = decodificar(args.tipo, dados)
    except (OSError, ValueError) as erro:
        parser.exit(2, f"Erro: {erro}\n")

    print(json.dumps(resultado, indent=2))


if __name__ == "__main__":
    main()
