import cv2
import sys
import numpy as np
import scipy.io as sio
from pose import *

pasta_lsp = __file__.replace("\\", "/").rsplit("/", 1)[0] + "/dados/lsp/"

# índice no LSP -> índice no MediaPipe (pescoço e topo da cabeça ficam de fora)
LSP_PARA_MP = {
    0: TORNOZELO_D, 1: JOELHO_D, 2: QUADRIL_D,
    3: QUADRIL_E, 4: JOELHO_E, 5: TORNOZELO_E,
    6: PUNHO_D, 7: COTOVELO_D, 8: OMBRO_D,
    9: OMBRO_E, 10: COTOVELO_E, 11: PUNHO_E,
}
NOMES_LSP = ["tornozelo D", "joelho D", "quadril D", "quadril E", "joelho E", "tornozelo E",
             "punho D", "cotovelo D", "ombro D", "ombro E", "cotovelo E", "punho E"]


# Devolve as imagens e um array (n, 14, 3) com x, y e visibilidade.
# O teste padrão do LSP são as imagens 1001 a 2000
def carregar_lsp(inicio=1, fim=2000):
    juntas = sio.loadmat(pasta_lsp + "joints.mat")["joints"]
    juntas = juntas.transpose(2, 1, 0)[inicio - 1:fim].copy()
    # no arquivo 1 é oculto e 0 é visível, inverte pra ficar igual ao MediaPipe
    juntas[:, :, 2] = 1 - juntas[:, :, 2]

    imgs = []
    for i in range(inicio, fim + 1):
        imgs.append(cv2.imread(pasta_lsp + f"images/im{i:04d}.jpg"))
    return imgs, juntas


# Um ponto acerta se o erro for menor que limiar * tronco.
# Tronco = ombro esquerdo até quadril direito. Imagem sem detecção conta como erro.
# Devolve o PCK geral e o de cada articulação
def pck(preds, juntas, limiar=0.2):
    acertos = np.zeros((len(juntas), len(LSP_PARA_MP)))

    for n in range(len(juntas)):
        pontos = preds[n]
        if pontos is None:
            continue
        gt = juntas[n]
        tronco = np.linalg.norm(gt[9, :2] - gt[2, :2])
        for k, (i_lsp, i_mp) in enumerate(LSP_PARA_MP.items()):
            erro = np.linalg.norm(pontos[i_mp, :2] - gt[i_lsp, :2])
            acertos[n, k] = erro < limiar * tronco

    return acertos.mean(), acertos.mean(axis=0)


if __name__ == "__main__":
    modelo = "full"
    if len(sys.argv) > 1:
        modelo = sys.argv[1]

    imgs, juntas = carregar_lsp(1001, 2000)
    detector = criar_detector(modelo)
    preds = [detectar(img, detector) for img in imgs]
    detector.close()

    geral, por_junta = pck(preds, juntas)
    sem_deteccao = sum(p is None for p in preds)

    print(f"\nModelo: {modelo}")
    print(f"Imagens: {len(imgs)} ({sem_deteccao} sem detecção)")
    for nome, v in zip(NOMES_LSP, por_junta):
        print(f"{nome}: {v * 100:.1f}%")
    print(f"PCK@0.2: {geral * 100:.1f}%")
