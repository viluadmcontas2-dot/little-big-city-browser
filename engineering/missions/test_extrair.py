import unittest
from collections import Counter
from pathlib import Path
import subprocess
import sys
import json

from extrair import extrair


class DadosDoJar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dados = extrair()

    def test_blocos_e_offsets(self):
        for chave, esperado in (
            ("fonte_missoes", ([1872, 5151], 23027, 426, 14, 23, 54)),
            ("fonte_tutorial", ([5151, 5539], 11092, 85, 33, 42, 130)),
        ):
            fonte = self.dados[chave]
            campos = ("bytes", "descomprimido_bytes", "linhas", "colunas",
                      "primeira_linha_offset", "bytes_por_linha")
            self.assertEqual(tuple(fonte[campo] for campo in campos), esperado)
            self.assertEqual(fonte["primeira_linha_offset"] + fonte["linhas"] *
                             fonte["bytes_por_linha"], fonte["descomprimido_bytes"])

    def test_tutorial_em_ordem_e_primeira_missao(self):
        etapas = self.dados["tutorial"]
        self.assertEqual(self.dados["sentinela_tutorial"], 30)
        self.assertEqual([e["linha"] for e in etapas], list(range(30)))
        self.assertEqual([e["bruta"][4] for e in etapas],
                         [0, 3, 4, 0, 5, 16, 0, 6, 7, 8, 9, 0, 10, 11, 12,
                          13, 14, 0, 15, 0, 17, 0, 6, 7, 8, 9, 10, 11, 0, 18])
        self.assertEqual([e["linha"] for e in etapas if e["entrada"] == "r.b[0] == 3"],
                         [8, 23])
        self.assertEqual(etapas[1]["avanca"], {"evento": "camera", "condicao": "s <= fp"})
        self.assertEqual(etapas[7]["avanca"], {"evento": "callback_tupla", "valores": [2, 28, 10]})
        self.assertEqual(etapas[20]["avanca"], {"evento": "codigo_ft", "valor": 17})
        sementes = [e["linha"] for e in etapas if {"comando": 1, "argumento": -1}
                    in e["efeitos_aQ_caso_3"]]
        self.assertEqual(sementes, [28])
        self.assertEqual(etapas[28]["efeitos_aQ_caso_3"],
                         [{"comando": 0, "argumento": 0}, {"comando": 1, "argumento": -1}])
        self.assertEqual(etapas[29]["avanca"]["valores"], [6, 28, 0])

    def test_catalogo_e_dependencias_iniciais(self):
        missoes = self.dados["missoes"]
        por_id = {m["id"]: m for m in missoes}
        self.assertEqual(list(por_id), list(range(1, 289)))
        self.assertEqual(Counter(len(m["objetivos"]) for m in missoes),
                         {1: 178, 2: 82, 3: 28})
        self.assertEqual(Counter(m["requisito"]["codigo"] for m in missoes),
                         {1: 98, 2: 10, 13: 180})
        for missao, anterior in [(2, 1), (288, 2), (3, 288)]:
            self.assertEqual(por_id[missao]["requisito"],
                             {"codigo": 13, "valor": anterior, "evento": "confirmar_missao"})
        self.assertEqual(por_id[1]["requisito"], {"codigo": 1, "valor": 2, "evento": "nivel_exato"})
        self.assertEqual(por_id[226]["requisito"],
                         {"codigo": 2, "valor": 170, "evento": "populacao_minima"})
        self.assertEqual(por_id[1]["objetivos"][0]["tipo"], 8)
        self.assertEqual(por_id[1]["objetivos"][0]["alvo"], 1)
        self.assertEqual(por_id[1]["objetivos"][0]["quantidade"], 2)
        self.assertEqual([(o["linha"], o["tipo"], o["alvo"], o["quantidade"])
                          for o in por_id[3]["objetivos"]],
                         [(2, 8, 500, 2), (3, 11, 501, 2)])

    def test_cli(self):
        script = Path(__file__).with_name("extrair.py")
        resultado = subprocess.run([sys.executable, str(script)], check=True,
                                   stdout=subprocess.PIPE)
        dados = json.loads(resultado.stdout)
        self.assertEqual(dados["versao"], "1.2.1")
        self.assertEqual(len(dados["missoes"]), 288)
        self.assertEqual(len(dados["tutorial"]), 30)


if __name__ == "__main__":
    unittest.main()
