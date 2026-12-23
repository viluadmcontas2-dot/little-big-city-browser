import unittest

import mapa_iso as iso


class MapaIsoTest(unittest.TestCase):
    def test_rotacao_e_bordas(self):
        for toque, tela in [
            ((0, 0), (0, 480)),
            ((479, 799), (799, 1)),
            ((480, 800), (800, 0)),
            ((272, 552), (552, 208)),
        ]:
            self.assertEqual(iso.toque_para_tela(toque), tela)
            self.assertEqual(iso.tela_para_toque(tela), toque)

    def test_ida_e_volta_de_cada_tile_logico(self):
        for mapa in iso.MAPAS:
            origem = iso.origem_iso(mapa)
            for meia_escala in (False, True):
                for i in range(66):
                    for j in range(66):
                        tile = (i, j)
                        toque = iso.tile_para_toque(tile, (137, 229), origem, meia_escala)
                        obtido = iso.toque_para_tile(toque, (137, 229), origem, meia_escala)
                        self.assertEqual(obtido, tile, (mapa, meia_escala, tile))
                        self.assertEqual(iso.mundo_para_tile(iso.ancora_tile(tile, origem), origem), tile)

    def test_exemplo_do_toque_ao_mundo_com_camera(self):
        origem = iso.origem_iso()
        self.assertEqual(origem, (3168, 240))
        self.assertEqual(iso.origem_iso("alternativo"), (1920, -48))
        self.assertEqual(iso.centro_tile((20, 12), origem), (3552, 1032))
        for camera, meia_escala, toque in [
            ((3000, 800), False, (248, 552)),
            ((1500, 400), True, (364, 276)),
        ]:
            self.assertEqual(iso.tile_para_toque((20, 12), camera, origem, meia_escala), toque)
            self.assertEqual(iso.toque_para_tile(toque, camera, origem, meia_escala), (20, 12))

    def test_arredondamento_e_empate_na_borda(self):
        origem = (3168, 240)
        self.assertEqual(iso.mundo_para_tile((3168, 239), origem), (0, 0))
        self.assertEqual(iso.mundo_para_tile((3167, 192), origem), (-1, -1))
        self.assertEqual(iso.mundo_para_tile((3214, 264), origem), (0, 0))
        self.assertEqual(iso.mundo_para_tile((3215, 264), origem), (1, 0))
        self.assertEqual(iso.mundo_para_tela((11, -3), (1, 1), True), (4, -2))
        self.assertEqual(iso.tela_para_mundo((4, -2), (1, 1), True), (10, -2))

    def test_limites_da_grade(self):
        for tile, indice in [
            ((0, 0), 0), ((20, 12), 812), ((65, 65), 4355),
            ((66, 0), -1), ((0, 66), -1), ((0, -1), -1), ((-1, 0), -1),
        ]:
            self.assertEqual(iso.indice_tile(tile), indice)

    def test_lotes_de_expansao(self):
        self.assertEqual(iso.centro_lote((0, 0)), (403, 131))
        for i in range(4):
            for j in range(4):
                self.assertEqual(iso.tela_para_lote(iso.centro_lote((i, j))), (i, j))
        self.assertIsNone(iso.tela_para_lote((403, 99 + 4 * 64)))

    def test_limites_e_movimento_da_camera(self):
        self.assertEqual(iso.limites_camera(), (5536, 3264))
        self.assertEqual(iso.limites_camera(meia_escala=True), (2368, 1392))
        self.assertEqual(iso.limites_camera("alternativo"), (3040, 1440))
        self.assertEqual(iso.limites_camera("alternativo", True), (1120, 480))
        self.assertEqual(iso.camera_inicial(), (2768, 1632))
        for meia_escala in (False, True):
            self.assertEqual(iso.arrastar_camera((100, 200), (240, 50), (250, 60),
                                                 meia_escala=meia_escala), (90, 210))
        self.assertEqual(iso.mover_camera((5, 475), (-60, 100), "alternativo", True), (0, 480))
        self.assertEqual(iso.mover_camera((3035, 5), (60, -100), "alternativo"), (3040, 0))

    def test_zoom_preserva_centro_quando_possivel(self):
        camera = (1001, 801)
        reduzida = iso.alternar_zoom(camera, True)
        self.assertEqual(reduzida, (300, 280))
        centro = (400, 240)
        self.assertEqual(iso.tela_para_mundo(centro, camera), (1401, 1041))
        self.assertEqual(iso.tela_para_mundo(centro, reduzida, True), (1400, 1040))
        self.assertEqual(iso.alternar_zoom(reduzida, False), (1000, 800))
        self.assertEqual(iso.alternar_zoom((0, 0), True), (0, 0))

    def test_sonda_e_ancora_do_objeto(self):
        origem = iso.origem_iso()
        toque, camera = (364, 276), (1500, 400)
        self.assertEqual(iso.tile_sonda_arrasto(toque, camera, origem, True), (19, 42))
        self.assertEqual(iso.toque_para_tile(toque, camera, origem, True), (20, 12))
        centro = (3552, 1032)
        for tamanho, ancora in enumerate(
            [(3504, 1032), (3456, 1008), (3408, 1032), (3360, 1008)], 1
        ):
            self.assertEqual(iso.ancora_objeto(centro, origem, tamanho), ancora)
        with self.assertRaises(ValueError):
            iso.ancora_objeto(centro, origem, 5)


if __name__ == "__main__":
    unittest.main()
