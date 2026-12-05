import os
import urllib.request

# baixa os 3 modelos do MediaPipe pra pasta modelos/
url = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_{0}/float16/latest/pose_landmarker_{0}.task"
os.makedirs("modelos", exist_ok=True)

for modelo in ["lite", "full", "heavy"]:
    arquivo = "modelos/pose_landmarker_" + modelo + ".task"
    if os.path.exists(arquivo):
        print(arquivo + " já existe")
        continue
    print("baixando " + arquivo)
    urllib.request.urlretrieve(url.format(modelo), arquivo)
