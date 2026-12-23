import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ler_rms import decodificar


SLOT_SAVE = bytes.fromhex(
    "01 00 01 02"
    " 01 FE 08 07 06 05 04 03 02 01"
    " 00 00 00 00 00 00 00 00 00 00"
    " 01 07 FE FF FF FF FF FF FF FF"
)
PASTA = Path(__file__).resolve().parent


class LeitorRMSTest(unittest.TestCase):
    def test_slotsave(self):
        self.assertEqual(
            decodificar("slotsave", SLOT_SAVE),
            {
                "bp": True, "bq": False, "aq": True, "slot_gravado": 2,
                "slots": [
                    {"slot": 1, "existe": True, "nivel": -2, "tempo_execucao_bruto": 0x0102030405060708},
                    {"slot": 2, "existe": False, "nivel": 0, "tempo_execucao_bruto": 0},
                    {"slot": 3, "existe": True, "nivel": 7, "tempo_execucao_bruto": -2},
                ],
            },
        )

    def test_tutorialsave(self):
        self.assertEqual(
            decodificar("tutorialsave", bytes.fromhex("01 00 02")),
            {"br": True, "c.w": False, "c.x": False},
        )

    def test_lang(self):
        self.assertEqual(decodificar("lang", bytes.fromhex("78 56 34 FF")), {"bA": -13347208})

    def test_tamanhos_invalidos(self):
        for tipo, dados in (
            ("slotsave", SLOT_SAVE),
            ("tutorialsave", bytes(3)),
            ("lang", bytes(4)),
        ):
            for incorreto in (dados[:-1], dados + b"\x00"):
                with self.subTest(tipo=tipo, tamanho=len(incorreto)):
                    with self.assertRaisesRegex(ValueError, f"esperados {len(dados)} bytes"):
                        decodificar(tipo, incorreto)

    def test_cli_somente_leitura(self):
        with tempfile.TemporaryDirectory(dir=PASTA) as pasta:
            payload = Path(pasta) / "sintetico.bin"
            payload.write_bytes(SLOT_SAVE)
            comando = [sys.executable, "-B", str(PASTA / "ler_rms.py"), "slotsave", str(payload)]
            resultado = subprocess.run(comando, check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(resultado.stdout)["slot_gravado"], 2)
            self.assertEqual(payload.read_bytes(), SLOT_SAVE)

            payload.write_bytes(SLOT_SAVE[:-1])
            resultado = subprocess.run(comando, capture_output=True, text=True)
            self.assertEqual(resultado.returncode, 2)
            self.assertIn("esperados 34 bytes", resultado.stderr)
            self.assertEqual(payload.read_bytes(), SLOT_SAVE[:-1])


if __name__ == "__main__":
    unittest.main()
