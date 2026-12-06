import cv2
import sys
import time
from pose import *
from geometria import angulos, suavizar_angulos

COR_ESQ = (255, 140, 0)
COR_DIR = (0, 140, 255)
COR_MEIO = (200, 200, 200)
COR_TEXTO = (255, 255, 255)

ESQUERDA = {OMBRO_E, COTOVELO_E, PUNHO_E, QUADRIL_E, JOELHO_E, TORNOZELO_E, CALCANHAR_E, PE_E}
DIREITA = {OMBRO_D, COTOVELO_D, PUNHO_D, QUADRIL_D, JOELHO_D, TORNOZELO_D, CALCANHAR_D, PE_D}


def cor_ligacao(i, j):
    if i in ESQUERDA and j in ESQUERDA:
        return COR_ESQ
    if i in DIREITA and j in DIREITA:
        return COR_DIR
    return COR_MEIO


# contorno preto pra ler em qualquer fundo
def escrever(img, texto, x, y, escala=0.6, cor=COR_TEXTO):
    cv2.putText(img, texto, (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, texto, (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, cor, 1, cv2.LINE_AA)


def desenhar(frame, pontos, angs=None, fps=None, contagem=None, vis_min=0.5):
    img = frame.copy()

    if pontos is not None:
        esp = max(2, int(img.shape[1] / 300))

        for i, j in CONEXOES:
            if pontos[i][3] < vis_min or pontos[j][3] < vis_min:
                continue
            p1 = (int(pontos[i][0]), int(pontos[i][1]))
            p2 = (int(pontos[j][0]), int(pontos[j][1]))
            cv2.line(img, p1, p2, cor_ligacao(i, j), esp, cv2.LINE_AA)

        for i in ESQUERDA | DIREITA:
            if pontos[i][3] < vis_min:
                continue
            centro = (int(pontos[i][0]), int(pontos[i][1]))
            cv2.circle(img, centro, esp + 2, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(img, centro, esp + 2, (0, 0, 0), 1, cv2.LINE_AA)

        if angs is None:
            angs = angulos(pontos, vis_min)

        # escreve pro lado de fora do corpo
        for meio, ang in angs.items():
            x, y = int(pontos[meio][0]), int(pontos[meio][1])
            if meio in ESQUERDA:
                escrever(img, f"{ang:.0f}", x + 10, y + 5)
            else:
                escrever(img, f"{ang:.0f}", x - 45, y + 5)

    linhas = []
    if fps is not None:
        linhas.append(f"FPS: {fps:.1f}")
    if contagem is not None:
        linhas.append(f"Repeticoes: {contagem}")
    if pontos is None:
        linhas.append("Nenhuma pessoa")

    if linhas:
        cv2.rectangle(img, (0, 0), (230, 15 + 30 * len(linhas)), (0, 0, 0), -1)
        for k, texto in enumerate(linhas):
            escrever(img, texto, 10, 32 + 30 * k, 0.7)

    return img


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso correto: python desenho.py <imagem|video|webcam> [lite|full|heavy]")
        sys.exit(1)

    entrada = sys.argv[1]
    modelo = "full"
    if len(sys.argv) > 2:
        modelo = sys.argv[2]

    frame = cv2.imread(entrada) if entrada != "webcam" else None

    if frame is not None:
        detector = criar_detector(modelo)
        img = desenhar(frame, detectar(frame, detector))
        detector.close()

        nome = entrada.replace("\\", "/").split("/")[-1].split(".")[0]
        cv2.imwrite("resultados/" + nome + "_pose.jpg", img)

        cv2.imshow('desenho', img)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        sys.exit(0)

    cap = cv2.VideoCapture(0 if entrada == "webcam" else entrada)
    if not cap.isOpened():
        print(f"Erro ao abrir: {entrada}")
        sys.exit(1)

    detector = criar_detector(modelo, video=True)
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30
    angs = {}
    n = 0
    inicio = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        if entrada == "webcam":
            ts = int((time.time() - inicio) * 1000)
        else:
            ts = int(n * 1000 / fps_video)

        pontos = detectar(frame, detector, ts)
        angs = suavizar_angulos(angs, angulos(pontos))
        n += 1

        img = desenhar(frame, pontos, angs, fps=n / (time.time() - inicio))
        cv2.imshow('desenho (q pra sair)', img)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    detector.close()
    cv2.destroyAllWindows()
