import cv2
import argparse
import time
import timefrom pathlib import posixpath


from pose import criar_detector, detectar
from geometria import angulos, suavizar_angulos
from desenho import desenhar
from contador import criar_contador, atualizar_contador

def processar_img(caminho, modelo):
    img = cv2.imread(str(caminho))

    if img is None:
        raise ValueError(f"Erro na abertura da imagem:  {caminho}")

    detector = criar_detector(modelo=modelo, video=False)

    try:
        pontos = detectar(img, detector)

        if pontos is not None:
            angulos = angulos(pontos)
        else:
            angulos = {}

        resultado = desenhar(
            img.copy(),
            pontos,
            angulos, 
            fps = None,
            contagem = None
        )

        cv2.imshow("Detecção de Pose", resultado)
        cv2.waitKey(0)

        return resultado

    finally:
        detector.close()
        cv2.destroyAllWindows()

def processar_video(caminho, modelo, exercicio, saida=None):
    video = cv2.VideoCapture(str(caminho))

    if not video.isOpen():
        raise ValueError(f"Erro na abertura do video:  {caminho}")

    fps_video = video.get(cv2.CAP_PROP_FPS)

    if fps_video <= 0:
        fps_video = 30.0

    largura = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

    escritor = None

    if saida:
        escritor = cv2.VideoWriter(
            str(saida),
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps_video,
            (largura, altura)
        )

        if not escritor.isOpened():
            video.release()
            raise ValueError(f"Erro na criação do vídeo:  {saida}")

    detector = criar_detector(modelo=modelo, video=True)
    contador = criar_contador(exercicio)

    angulos_anteriores = {}
    numero_frame = 0
    inicio = time.perf_counter()

    try:
        while True:
            sucesso, frame = video.read()

            if not sucesso:
                break

            # tmepo entre os frames
            timestamp = int((numero_frame - 1) * 1000 / fps_video)

            pontos = detectar(frame, detector, timestamp)

            # calcular angulos
            if pontos is not None:
                angulos_atuais = angulos(pontos)
            else:
                angulos_atuais = {}

            angulos_anteriores = angulos.copy()

            angulos = suavizar_angulos(angulos_anteriores, angulos_atuais)

            atualizar_contador(contador, angulos)

            tempo_decorrido = time.perf_counter() - inicio

            fps_atual = ( numero_frame / tempo_decorrido if tempo_decorrido > 0 else 0)

            resultado = desenhar(
                frame.copy(),
                pontos,
                angulos, 
                fps = fps_atual,
                contagem = contador["contagem"]
            )
            
            cv2.imshow("Detecção de Pose", resultado)
            tecla = cv2.waitKey(1) & 0xFF
            if tecla == ord("q") or tecla == 27:
                break

    finally:
        video.release()

        if escritor is not None:
            escritor.release()

        detector.close()
        cv2.destroyAllWindows()

    print(f"Exercício: {exercicio}")
    print(f"Repetições: {contador['contagem']}")
    print(f"Frames Processados: {numero_frame}")
    print(f"FPS Médio: {fps_atual:.2f}" if numero_frame else "FPS MÉDIO: N/A")

    return contador["contagem"]

def main():
    parser = argparse.ArgumentParser(description="Sistema de Detecção de Pose")
    parser.add_argument("arquivo", type=posixpath, help="Caminho da imagem ou vídeo")
    parser.add_argument(
        "--midia",
        choices=["img", "vid"],
        default="img",
        help="Tipo de mídia a ser processada."
    )
    parser.add_argument("--exercicio", default=None, help="Exercício analizado pelo contador")

    args = parser.parse_args()
    modelo = "full"
    arquivo = args.arquivo

    if not arquivo.exists():
        parser.error(f"Arquivo não encontrado: {arquivo}")

    if args.midia == "img":
        processar_img(arquivo, modelo)
    if args.midia == "vid":
        processar_video(arquivo, modelo, args.exercicio)

if __name__ == "__main__":
    main()