from lzma import FORMAT_ALONE, LZMADecompressor
from pathlib import Path
from struct import iter_unpack, unpack_from
import unittest
from zipfile import ZipFile

import economia as e


class EconomiaTest(unittest.TestCase):
    def test_inicio_e_tetos(self):
        self.assertEqual(e.saldo_inicial(), (2000, 25))
        self.assertEqual(e.saldo_inicial(energia_ativa=False), (2000, None))
        self.assertEqual([e.teto_energia(n) for n in (11, 12, 35, 36, 50)], [25, 26, 49, 50, 50])
        for nivel in (0, 51):
            with self.assertRaises(ValueError):
                e.teto_energia(nivel)

    def test_moedas_credito_debito_e_overflow(self):
        self.assertEqual(e.ajustar_moedas(10, 20), 30)
        self.assertEqual(e.ajustar_moedas(10, -11), 0)
        self.assertEqual(e.ajustar_moedas(2**31 - 1, 1), 0)

    def test_gastos_acima_no_limite_e_zero(self):
        for gastar in (e.gastar_moedas, lambda saldo, custo: e.gastar_energia(saldo, custo, 1)):
            with self.subTest(gastar=gastar):
                self.assertEqual(gastar(5, 0), (True, 5))
                self.assertEqual(gastar(5, 6), (False, 5))
                self.assertEqual(gastar(5, 5), (True, 0))
                self.assertEqual(gastar(0, 1), (False, 0))
                with self.assertRaises(ValueError):
                    gastar(5, -1)

    def test_energia_cap_excedente_e_modo_inativo(self):
        self.assertEqual(e.ajustar_energia(24, 4, 1), 25)
        self.assertEqual(e.ajustar_energia(28, 4, 1), 28)
        self.assertEqual(e.ajustar_energia(28, 4, 1, limitar=False), 32)
        self.assertEqual(e.ajustar_energia(3, -4, 1), 0)
        self.assertEqual(e.gastar_energia(28, 1, 1), (True, 27))
        self.assertIsNone(e.ajustar_energia(None, 4, 1))
        self.assertEqual(e.gastar_energia(None, 99, 1), (True, None))

    def test_regeneracao_inicio_e_comparacao_estrita(self):
        self.assertEqual(e.regenerar_energia(None, 1, 999, -1), (None, -1))
        self.assertEqual(e.regenerar_energia(20, 1, 300_000, -1), (20, 300_000))
        self.assertEqual(e.regenerar_energia(20, 1, 119_999, 0), (20, 0))
        self.assertEqual(e.regenerar_energia(20, 1, 120_000, 0), (20, 0))
        self.assertEqual(e.regenerar_energia(20, 1, 120_001, 0), (21, 120_000))
        self.assertEqual(e.regenerar_energia(20, 1, 240_000, 0), (21, 120_000))
        self.assertEqual(e.regenerar_energia(20, 1, 240_001, 0), (22, 240_000))

    def test_regeneracao_teto_reinicia_marco_no_tick_e_preserva_excedente(self):
        self.assertEqual(e.regenerar_energia(24, 1, 240_001, 0), (25, 240_001))
        self.assertEqual(e.regenerar_energia(25, 1, 120_000, 0), (25, 0))
        self.assertEqual(e.regenerar_energia(25, 1, 120_001, 0), (25, 120_001))
        self.assertEqual(e.regenerar_energia(30, 1, 120_001, 0), (30, 120_001))
        self.assertEqual(e.regenerar_energia(2**31 - 1, 1, 120_001, 0), (0, 120_000))

    def test_regeneracao_conserva_intervalos_ate_o_teto(self):
        for nivel in (1, 12, 36, 50):
            teto = e.teto_energia(nivel)
            for inicial in range(teto + 3):
                for decorrido in (0, 120_000, 120_001, 240_000, 360_010, 10_000_000):
                    agora = 37 + decorrido
                    passos = max(0, (decorrido - 1) // 120_000)
                    if passos and inicial + passos >= teto:
                        energia, marco = max(inicial, teto), agora
                    else:
                        energia, marco = inicial + passos, 37 + passos * 120_000
                    self.assertEqual(e.regenerar_energia(inicial, nivel, agora, 37), (energia, marco))

    def test_lotes_moedas_nas_fronteiras(self):
        for premio, itens in (
            (-1, ()), (0, ()), (1, (1,)), (100, (100,)), (101, (50, 51)),
            (400, (100,) * 4), (401, (80, 80, 80, 80, 81)),
            (500, (100,) * 5), (501, (100, 100, 100, 100, 101)),
            (1003, (200, 200, 200, 200, 203)),
        ):
            with self.subTest(premio=premio):
                self.assertEqual(e.lotes_moedas(premio), itens)
        saldo = 30
        for parcela in e.lotes_moedas(101):
            saldo = e.ajustar_moedas(saldo, parcela)
        self.assertEqual(saldo, 131)

    def test_missao_itens_positivos_e_denominacoes_de_xp(self):
        self.assertEqual(e.recompensa_missao(101, 112), ((50, 51), (100, 10, 1, 1)))
        self.assertEqual(e.recompensa_missao(101, -1), ((50, 51), ()))
        self.assertEqual(e.recompensa_missao(0, 10), ((), (10,)))
        self.assertEqual(e.lotes_xp(99), (10,) * 9 + (1,) * 9)

    def test_producao_arredonda_bonus_individualmente(self):
        self.assertEqual(e.recompensa_producao_moedas(99, 1, 1), 99)
        self.assertEqual(e.recompensa_producao_moedas(101, 25, 5), 131)
        self.assertEqual(e.recompensa_producao_moedas(99, -1, 0), 99)
        self.assertEqual(e.recompensa_producao_moedas(50_000, 50_000, 0), -17_899_672)

    def test_combo_niveis_pares_e_impares(self):
        self.assertEqual(e.bonus_combo(1, -1), 0)
        self.assertEqual(e.bonus_combo(2, 0), 3)
        self.assertEqual(e.bonus_combo(3, 1), 15)
        self.assertEqual(e.bonus_combo(50, 9), 4125)

    def test_nivel_xp_exato_multiplos_niveis_e_teto(self):
        self.assertEqual(e.avancar_nivel(1, 9, 3), (1, 9, 3))
        self.assertEqual(e.avancar_nivel(1, 10, 3), (2, 0, 25))
        self.assertEqual(e.avancar_nivel(1, 26, 3), (3, 1, 25))
        self.assertEqual(e.avancar_nivel(11, 100, 25), (12, 0, 26))
        self.assertEqual(e.avancar_nivel(11, 100, 30), (12, 0, 30))
        self.assertEqual(e.avancar_nivel(49, 1926, None), (50, 1, None))
        self.assertEqual(e.avancar_nivel(50, 9999, 1), (50, 9999, 1))


JAR = Path(__file__).resolve().parents[2] / "original" / "game.jar"


@unittest.skipUnless(JAR.is_file(), "JAR original ausente, auditoria de tabelas opcional")
class EvidenciaJarTest(unittest.TestCase):
    def test_tabelas_completas_no_recurso_original(self):
        with ZipFile(JAR) as jar:
            manifesto = jar.read("META-INF/MANIFEST.MF").decode("utf-8").splitlines()
            self.assertIn("MIDlet-Name: Little Big City", manifesto)
            self.assertIn("MIDlet-Version: 1.2.1", manifesto)
            recurso = jar.read("9")
        self.assertEqual(unpack_from("<HHH", recurso), (14, 1, 0))
        for indice, valores in ((10, e.XP_POR_NIVEL), (11, e.TETOS_ENERGIA)):
            with self.subTest(indice=indice):
                inicio, fim = unpack_from("<II", recurso, 6 + 4 * indice)
                bloco = recurso[inicio:fim]
                self.assertEqual(bloco[0], 129)
                tamanho = int.from_bytes(bloco[6:14], "little")
                self.assertEqual(tamanho, 261)
                lzma = LZMADecompressor(format=FORMAT_ALONE)
                tabela = lzma.decompress(bloco[1:], max_length=tamanho)
                self.assertEqual(tabela[:11], bytes.fromhex("00 00 00 00 02 00 32 00 01 04 48"))
                self.assertEqual(list(iter_unpack("<bi", tabela[11:])), list(enumerate(valores, 1)))


if __name__ == "__main__":
    unittest.main()
