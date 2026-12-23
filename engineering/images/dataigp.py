"""Extrai e remonta o recurso dataIGP do Little Big City 1.2.1."""

import argparse
from hashlib import sha256
from pathlib import Path
from shutil import rmtree
from struct import pack, unpack_from
from time import perf_counter
from uuid import uuid4
from zipfile import BadZipFile, ZipFile
from zlib import crc32


# Quantidades observadas por bloco no JAR 1.2.1, na ordem do carregador.
IMAGE_COUNTS = (0, 0, 1, 15, 3, 2, 4, 4, 1)
OFFSET_COUNT = len(IMAGE_COUNTS) + 1
HEADER_SIZE = 2 + 4 * OFFSET_COUNT
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_png(data, name):
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError(f"{name}: assinatura PNG ausente")
    pos = len(PNG_SIGNATURE)
    while pos + 12 <= len(data):
        size, kind = unpack_from(">I4s", data, pos)
        end = pos + 8 + size
        if end + 4 > len(data):
            raise ValueError(f"{name}: chunk PNG truncado")
        if pos == len(PNG_SIGNATURE) and (kind != b"IHDR" or size != 13):
            raise ValueError(f"{name}: IHDR inválido")
        if crc32(data[pos + 4:end]) != unpack_from(">I", data, end)[0]:
            raise ValueError(f"{name}: CRC incorreto em {kind!r}")
        pos = end + 4
        if kind == b"IEND" and size == 0 and pos == len(data):
            return
        if kind == b"IEND":
            break
    raise ValueError(f"{name}: IEND inválido ou ausente")


def layout():
    for block, count in enumerate(IMAGE_COUNTS):
        images = [f"{block:02d}-{i:02d}.png" for i in range(count)]
        opaque = f"{block:02d}.bin" if block < 3 else None
        yield images, opaque


def extract(data, folder):
    if len(data) < HEADER_SIZE or unpack_from("<H", data)[0] != OFFSET_COUNT:
        raise ValueError("Cabeçalho incompatível com o dataIGP 1.2.1")
    offsets = unpack_from(f"<{OFFSET_COUNT}I", data, 2)
    if (offsets[0] != 0 or offsets[-1] != len(data) - HEADER_SIZE
            or list(offsets) != sorted(offsets)):
        raise ValueError("Tabela de offsets inválida")

    files = {}
    for (start, end), (images, opaque) in zip(zip(offsets, offsets[1:]), layout()):
        block = data[HEADER_SIZE + start:HEADER_SIZE + end]
        pos = 0
        for name in images:
            if pos + 2 > len(block):
                raise ValueError(f"{name}: tamanho ausente")
            size = unpack_from("<H", block, pos)[0]
            pos += 2
            if pos + size > len(block):
                raise ValueError(f"{name}: imagem truncada")
            image = block[pos:pos + size]
            validate_png(image, name)
            files[name] = image
            pos += size
        if opaque:
            files[opaque] = block[pos:]
        elif pos != len(block):
            raise ValueError(f"Dados extras no bloco em {start}")

    folder.mkdir()
    for name, content in files.items():
        with (folder / name).open("xb") as output:
            output.write(content)


def rebuild(folder):
    payload = bytearray()
    offsets = [0]
    for images, opaque in layout():
        for name in images:
            image = (folder / name).read_bytes()
            if len(image) > 0xFFFF:
                raise ValueError(f"{name}: excede 65.535 bytes")
            validate_png(image, name)
            payload.extend(pack("<H", len(image)))
            payload.extend(image)
        if opaque:
            payload.extend((folder / opaque).read_bytes())
        offsets.append(len(payload))
    return pack(f"<H{OFFSET_COUNT}I", OFFSET_COUNT, *offsets) + payload


def read_resource(jar):
    with ZipFile(jar) as archive:
        return archive.read("dataIGP")


def test_roundtrip(jar):
    started = perf_counter()
    original = read_resource(jar)
    temp = Path(__file__).resolve().parent / f"teste-dataigp-{uuid4().hex}"
    temp.mkdir()
    try:
        folder = temp / "extraido"
        extract(original, folder)
        result = rebuild(folder)
    finally:
        rmtree(temp)
    if result != original:
        raise ValueError("dataIGP remontado difere do original")
    print(f"OK | {sum(IMAGE_COUNTS)} PNGs | {len(original)} bytes idênticos | "
          f"{perf_counter() - started:.3f} s")
    print(f"SHA-256 (original e remontado) {sha256(result).hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    extract_cmd = sub.add_parser("extrair", help="extrai dataIGP de um JAR")
    extract_cmd.add_argument("jar", type=Path)
    extract_cmd.add_argument("pasta", type=Path, help="nova pasta de saída")
    pack_cmd = sub.add_parser("remontar", help="grava uma cópia avulsa de dataIGP")
    pack_cmd.add_argument("pasta", type=Path)
    pack_cmd.add_argument("saida", type=Path, help="novo arquivo dataIGP")
    test_cmd = sub.add_parser("testar", help="compara o original e o remontado")
    test_cmd.add_argument("jar", type=Path)
    args = parser.parse_args()

    try:
        if args.command == "extrair":
            extract(read_resource(args.jar), args.pasta)
            print(f"{sum(IMAGE_COUNTS)} PNGs e 3 arquivos binários em {args.pasta}")
        elif args.command == "remontar":
            result = rebuild(args.pasta)
            with args.saida.open("xb") as output:
                output.write(result)
            print(f"{len(result)} bytes gravados em {args.saida}")
        else:
            test_roundtrip(args.jar)
    except (OSError, ValueError, KeyError, BadZipFile) as error:
        parser.exit(1, f"Erro: {error}\n")


if __name__ == "__main__":
    main()
