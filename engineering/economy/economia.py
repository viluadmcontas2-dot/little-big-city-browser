"""Funções puras para conferir regras econômicas do JAR Little Big City 1.2.1."""

INTERVALO_ENERGIA_MS = 120_000
MOEDAS_INICIAIS = 2_000
TETOS_ENERGIA = (25,) * 11 + tuple(range(26, 50)) + (50,) * 15
XP_POR_NIVEL = (
    0, 10, 15, 20, 25, 30, 40, 50, 60, 70,
    85, 100, 115, 130, 145, 175, 190, 210, 230, 250,
    275, 300, 325, 350, 375, 405, 435, 465, 495, 525,
    565, 605, 645, 685, 725, 785, 845, 905, 965, 1025,
    1105, 1185, 1265, 1345, 1425, 1525, 1625, 1725, 1825, 1925,
)


def _int_java(valor: int) -> int:
    return (valor + 2**31) % 2**32 - 2**31


def _dividir_por_100(valor: int) -> int:
    return valor // 100 if valor >= 0 else -(-valor // 100)


def teto_energia(nivel: int) -> int:
    """Capacidade do nível, de 1 a 50 (j.E, coluna 1 do recurso 9/11)."""
    if not 1 <= nivel <= len(TETOS_ENERGIA):
        raise ValueError("O nível deve estar entre 1 e 50.")
    return TETOS_ENERGIA[nivel - 1]


def saldo_inicial(energia_ativa: bool = True) -> tuple[int, int | None]:
    """Retorna as moedas e a energia inicial, ou None se inativa (j.N)."""
    return MOEDAS_INICIAIS, teto_energia(1) if energia_ativa else None


def ajustar_moedas(saldo: int, delta: int) -> int:
    """Aplica a variação de saldo de j.k(int)."""
    return max(0, _int_java(saldo + delta))


def gastar_moedas(saldo: int, custo: int) -> tuple[bool, int]:
    """Retorna (aceito, saldo) para um custo em moedas (j.l(int))."""
    if custo < 0:
        raise ValueError("O custo deve ser não negativo.")
    if saldo < custo:
        return False, saldo
    return True, ajustar_moedas(saldo, -custo)


def ajustar_energia(
    energia: int | None, delta: int, nivel: int, *, limitar: bool = True
) -> int | None:
    """Aplica a variação de j.b(int, boolean) à energia ativa."""
    if energia is None:
        return None
    teto = teto_energia(nivel)
    nova = _int_java(energia + delta)
    if nova > teto and limitar:
        nova = max(energia, teto)
    return max(0, nova)


def gastar_energia(energia: int | None, custo: int, nivel: int) -> tuple[bool, int | None]:
    """Retorna (aceito, energia) para um custo de ação (j.j(int))."""
    if custo < 0:
        raise ValueError("O custo deve ser não negativo.")
    if energia is None:
        return True, None
    if energia < custo:
        return False, energia
    return True, ajustar_energia(energia, -custo, nivel, limitar=False)


def regenerar_energia(
    energia: int | None, nivel: int, agora_ms: int, marco_ms: int
) -> tuple[int | None, int]:
    """Um passo de j.J(): retorna (energia, marco_ms) no relógio do jogo."""
    if energia is None:
        return None, marco_ms
    if marco_ms == -1:
        return energia, agora_ms
    teto = teto_energia(nivel)
    while agora_ms - marco_ms > INTERVALO_ENERGIA_MS:
        marco_ms += INTERVALO_ENERGIA_MS
        nova = _int_java(energia + 1)
        energia = max(0, nova if nova <= teto else max(energia, teto))
        if energia >= teto:
            return energia, agora_ms
    return energia, marco_ms


def lotes_moedas(recompensa: int) -> tuple[int, ...]:
    """Itens gerados por j.c(int, i), em ordem de emissão."""
    if recompensa <= 0:
        return ()
    quantidade = min(5, (recompensa + 99) // 100)
    parcela = recompensa // quantidade
    return (parcela,) * (quantidade - 1) + (recompensa - parcela * (quantidade - 1),)


def lotes_xp(recompensa: int) -> tuple[int, ...]:
    """Itens de XP gerados por j.b(int, i), em ordem de emissão."""
    centenas, resto = divmod(max(0, recompensa), 100)
    dezenas, unidades = divmod(resto, 10)
    return (100,) * centenas + (10,) * dezenas + (1,) * unidades


def recompensa_missao(moedas: int, xp: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Itens de moedas e XP, a partir das colunas 27 e 28 de p.d()."""
    return lotes_moedas(moedas), lotes_xp(xp)


def recompensa_producao_moedas(base: int, percentual_a: int, percentual_b: int) -> int:
    """Total antes da divisão em itens no ramo monetário de i.f(), caso 14."""
    adicional_a = _dividir_por_100(_int_java(base * percentual_a))
    adicional_b = _dividir_por_100(_int_java(base * percentual_b))
    return _int_java(base + adicional_a + adicional_b)


def bonus_combo(nivel: int, indice: int) -> int:
    """Moedas do combo para o índice interno eL (j.aI())."""
    teto_energia(nivel)
    if indice < 0:
        return 0
    return (3 * nivel + nivel % 2) * (indice + 1) * (indice + 2) // 4


def avancar_nivel(nivel: int, xp: int, energia: int | None) -> tuple[int, int, int | None]:
    """Resolve o XP acumulado e a recarga por nível de j.Z()."""
    teto_energia(nivel)
    nivel_anterior = nivel
    while nivel < 50 and xp >= XP_POR_NIVEL[nivel]:
        xp -= XP_POR_NIVEL[nivel]
        nivel += 1
    if nivel > nivel_anterior and energia is not None:
        energia = max(energia, teto_energia(nivel))
    return nivel, xp, energia
