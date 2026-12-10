import cv2
import time
import sys
from pathlib import Path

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
            angs = angulos(pontos)
        else:
            angs = {}

        resultado = desenhar(
            img.copy(),
            pontos,
            angs, 
            fps = None,
            contagem = None
        )
        
        altura_tela = 650
        largura_tela = 1000

        escala = min(
            largura_tela / resultado.shape[1],
            altura_tela / resultado.shape[0]
        )

        novo_tamanho = (
            int(resultado.shape[1] * escala),
            int(resultado.shape[0] * escala)
        )

        resultado_exibicao = cv2.resize(
            resultado,
            novo_tamanho,
            interpolation=cv2.INTER_AREA
        )

        cv2.imshow("Detecção de Pose", resultado_exibicao)

        #cv2.imshow("Detecção de Pose", resultado)
        cv2.waitKey(0)

        return resultado

    finally:
        detector.close()
        cv2.destroyAllWindows()


def processar_video(caminho, modelo, exercicio):
    video = cv2.VideoCapture(str(caminho))

    if not video.isOpened():
        raise ValueError(f"Erro na abertura do video:  {caminho}")

    fps_video = video.get(cv2.CAP_PROP_FPS)

    if fps_video <= 0:
        fps_video = 30.0

    largura = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

    escritor = None

    detector = criar_detector(modelo=modelo, video=True)
    contador = criar_contador(exercicio)

    angulos_anteriores = {}
    angulos_suavizados = {}

    numero_frame = 0
    inicio = time.perf_counter()

    try:
        while True:
            sucesso, frame = video.read()

            if not sucesso:
                break

            numero_frame += 1

            # tmepo entre os frames
            timestamp = int((numero_frame - 1) * 1000 / fps_video)

            pontos = detectar(frame, detector, timestamp)

            # calcular angulos do frame
            if pontos is not None:
                angulos_atuais = angulos(pontos)
            else:
                angulos_atuais = {}

            #suavizar angulos
            angulos_suavizados = suavizar_angulos(angulos_anteriores, angulos_atuais)

            #atualiza contador
            atualizar_contador(contador, angulos_suavizados)

            #fps atual
            tempo_decorrido = time.perf_counter() - inicio
            fps_atual = ( numero_frame / tempo_decorrido if tempo_decorrido > 0 else 0)

            #saida
            resultado = desenhar(
                frame.copy(),
                pontos,
                angulos_suavizados, 
                fps = fps_atual,
                contagem = contador["contagem"]
            )
            

            altura_tela = 650
            largura_tela = 1000

            escala = min(
                largura_tela / resultado.shape[1],
                altura_tela / resultado.shape[0]
            )

            novo_tamanho = (
                int(resultado.shape[1] * escala),
                int(resultado.shape[0] * escala)
            )

            resultado_exibicao = cv2.resize(
                resultado,
                novo_tamanho,
                interpolation=cv2.INTER_AREA
            )

            cv2.imshow("Detecção de Pose", resultado_exibicao)


            #cv2.imshow("Detecção de Pose", resultado)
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
    if len(sys.argv) < 3:
        print("Uso: python main.py <arquivo> [img|vid] [exercício]")
        return
    
    arquivo = Path(sys.argv[1])
    midia = sys.argv[2] if len(sys.argv) > 2 else "img"
    exercicio = sys.argv[3] if len(sys.argv) > 3 else None

    # Mensagens de erro na passagem dos parametros
    if not arquivo.exists():
        print(f"Arquivo não encontrado: {arquivo}.")
        return

    if midia not in ["img", "vid"]:
        print("Tipo de mídia inválido. Use 'img' ou 'vid'.")
        return

    # Processamento
    modelo = "full"
    if midia == "img":
        processar_img(arquivo, modelo)
    else:
        processar_video(arquivo, modelo, exercicio)

if __name__ == "__main__":
    main()