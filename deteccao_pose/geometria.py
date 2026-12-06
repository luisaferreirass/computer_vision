import numpy as np
from pose import *

ARTICULACOES = {
    JOELHO_E: (QUADRIL_E, JOELHO_E, TORNOZELO_E),
    JOELHO_D: (QUADRIL_D, JOELHO_D, TORNOZELO_D),
    COTOVELO_E: (OMBRO_E, COTOVELO_E, PUNHO_E),
    COTOVELO_D: (OMBRO_D, COTOVELO_D, PUNHO_D),
    QUADRIL_E: (OMBRO_E, QUADRIL_E, JOELHO_E),
    QUADRIL_D: (OMBRO_D, QUADRIL_D, JOELHO_D),
}


# ângulo em b, só com x e y (o z é muito ruidoso)
def angulo(a, b, c):
    ba = np.array(a[:2], dtype=float) - np.array(b[:2], dtype=float)
    bc = np.array(c[:2], dtype=float) - np.array(b[:2], dtype=float)

    normas = np.linalg.norm(ba) * np.linalg.norm(bc)
    if normas == 0:
        return None

    cos = np.clip(np.dot(ba, bc) / normas, -1, 1)
    return float(np.degrees(np.arccos(cos)))


def angulos(pontos, vis_min=0.5):
    res = {}
    if pontos is None:
        return res

    for meio, (i, j, k) in ARTICULACOES.items():
        if min(pontos[i][3], pontos[j][3], pontos[k][3]) < vis_min:
            continue
        ang = angulo(pontos[i], pontos[j], pontos[k])
        if ang is not None:
            res[meio] = ang
    return res


# média exponencial
def suavizar(anterior, atual, alfa=0.3):
    if anterior is None:
        return atual
    if atual is None:
        return anterior
    return alfa * atual + (1 - alfa) * anterior


# articulação que sumiu sai do dicionário, quando voltar recomeça do zero
def suavizar_angulos(anteriores, atuais, alfa=0.3):
    res = {}
    for meio in atuais:
        res[meio] = suavizar(anteriores.get(meio), atuais[meio], alfa)
    return res


if __name__ == "__main__":
    print(f"90 graus: {angulo((0, 1), (0, 0), (1, 0)):.1f}")
    print(f"180 graus: {angulo((-1, 0), (0, 0), (1, 0)):.1f}")
    print(f"45 graus: {angulo((1, 1), (0, 0), (1, 0)):.1f}")
    print(f"0 graus: {angulo((2, 0), (0, 0), (1, 0)):.1f}")

    np.random.seed(0)
    real = 120 + 40 * np.sin(np.linspace(0, 4 * np.pi, 200))
    medido = real + np.random.normal(0, 8, 200)
    s = None
    suave = []
    for m in medido:
        s = suavizar(s, m)
        suave.append(s)
    suave = np.array(suave)
    print(f"variação quadro a quadro: medido {np.abs(np.diff(medido)).mean():.2f}, suavizado {np.abs(np.diff(suave)).mean():.2f}")
