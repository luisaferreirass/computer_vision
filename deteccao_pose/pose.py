import cv2
import sys
import time
import numpy as np
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

# python pose.py imgs/foto.jpg
# python pose.py videos/agachamento.mp4 lite
# python pose.py webcam heavy

pasta_modelos = __file__.replace("\\", "/").rsplit("/", 1)[0] + "/modelos/"

# índices dos pontos do MediaPipe (E/D do ponto de vista da pessoa)
NARIZ = 0
OMBRO_E, OMBRO_D = 11, 12
COTOVELO_E, COTOVELO_D = 13, 14
PUNHO_E, PUNHO_D = 15, 16
QUADRIL_E, QUADRIL_D = 23, 24
JOELHO_E, JOELHO_D = 25, 26
TORNOZELO_E, TORNOZELO_D = 27, 28
CALCANHAR_E, CALCANHAR_D = 29, 30
PE_E, PE_D = 31, 32

# ligações do esqueleto (rosto e mãos ficam de fora, não usamos)
CONEXOES = [
    (OMBRO_E, OMBRO_D), (OMBRO_E, QUADRIL_E), (OMBRO_D, QUADRIL_D), (QUADRIL_E, QUADRIL_D),
    (OMBRO_E, COTOVELO_E), (COTOVELO_E, PUNHO_E),
    (OMBRO_D, COTOVELO_D), (COTOVELO_D, PUNHO_D),
    (QUADRIL_E, JOELHO_E), (JOELHO_E, TORNOZELO_E), (TORNOZELO_E, CALCANHAR_E), (CALCANHAR_E, PE_E), (TORNOZELO_E, PE_E),
    (QUADRIL_D, JOELHO_D), (JOELHO_D, TORNOZELO_D), (TORNOZELO_D, CALCANHAR_D), (CALCANHAR_D, PE_D), (TORNOZELO_D, PE_D),
]


# modelo: lite, full ou heavy
# video=True usa o modo VIDEO, que acompanha a pessoa entre os quadros
# (mais estável que detectar cada quadro do zero)
def criar_detector(modelo="full", video=False):
    opcoes = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=pasta_modelos + "pose_landmarker_" + modelo + ".task"),
        running_mode=vision.RunningMode.VIDEO if video else vision.RunningMode.IMAGE,
        num_poses=1
    )
    return vision.PoseLandmarker.create_from_options(opcoes)


detector_padrao = None

# Devolve um array (33, 4) com x, y (em pixels), z e visibilidade de cada ponto,
# ou None se não achou ninguém.
# Sem detector usa o full no modo imagem. No modo vídeo tem que passar
# o tempo do quadro em ms (ts), e ele tem que ir sempre aumentando
def detectar(frame, detector=None, ts=None):
    global detector_padrao
    if detector is None:
        if detector_padrao is None:
            detector_padrao = criar_detector()
        detector = detector_padrao

    h, w = frame.shape[:2]
    # o MediaPipe quer RGB
    img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    if ts is None:
        resultado = detector.detect(img)
    else:
        resultado = detector.detect_for_video(img, ts)

    if not resultado.pose_landmarks:
        return None

    # x e y vêm normalizados (0 a 1), multiplica pelo tamanho da imagem
    pontos = np.array([[p.x * w, p.y * h, p.z, p.visibility] for p in resultado.pose_landmarks[0]], dtype=np.float32)
    return pontos


# só pra testar, o desenho de verdade fica no desenho.py
def marcar_pontos(frame, pontos):
    img = frame.copy()
    if pontos is not None:
        for x, y, z, vis in pontos:
            if vis > 0.5:
                cv2.circle(img, (int(x), int(y)), 4, (0, 255, 0), -1)
    return img


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso correto: python pose.py <imagem|video|webcam> [lite|full|heavy]")
        sys.exit(1)

    entrada = sys.argv[1]
    modelo = "full"
    if len(sys.argv) > 2:
        modelo = sys.argv[2]

    frame = cv2.imread(entrada) if entrada != "webcam" else None

    # imagem
    if frame is not None:
        detector = criar_detector(modelo)
        pontos = detectar(frame, detector)
        detector.close()
        if pontos is None:
            print("Nenhuma pessoa encontrada")
            sys.exit(1)

        print(pontos.shape)
        print(f"ombro esq.: x={pontos[OMBRO_E][0]:.1f} y={pontos[OMBRO_E][1]:.1f} vis={pontos[OMBRO_E][3]:.2f}")
        print(f"joelho esq.: x={pontos[JOELHO_E][0]:.1f} y={pontos[JOELHO_E][1]:.1f} vis={pontos[JOELHO_E][3]:.2f}")

        cv2.imshow('pose', marcar_pontos(frame, pontos))
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        sys.exit(0)

    # vídeo ou webcam
    cap = cv2.VideoCapture(0 if entrada == "webcam" else entrada)
    if not cap.isOpened():
        print(f"Erro ao abrir: {entrada}")
        sys.exit(1)

    detector = criar_detector(modelo, video=True)
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30
    n = 0
    inicio = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        # no arquivo usa o tempo do próprio vídeo, na webcam o relógio
        if entrada == "webcam":
            ts = int((time.time() - inicio) * 1000)
        else:
            ts = int(n * 1000 / fps_video)

        pontos = detectar(frame, detector, ts)
        n += 1

        img = marcar_pontos(frame, pontos)
        fps = n / (time.time() - inicio)
        cv2.putText(img, f"{fps:.1f} FPS ({modelo})", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.imshow('pose (q pra sair)', img)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    detector.close()
    cv2.destroyAllWindows()
