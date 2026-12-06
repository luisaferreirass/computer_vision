import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# baixa os 3 modelos do MediaPipe e o LSP (site original fora do ar, usa um mirror no Hugging Face)
url = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_{0}/float16/latest/pose_landmarker_{0}.task"
url_lsp = "https://huggingface.co/datasets/LiuRunky/Leeds_Sports_Pose/resolve/main/"


# se cair no meio apaga o pedaço, aí é só rodar de novo
def baixar(url, arquivo):
    if os.path.exists(arquivo):
        return True
    try:
        urllib.request.urlretrieve(url, arquivo)
        return True
    except Exception as e:
        print(f"falhou {arquivo}: {e}")
        if os.path.exists(arquivo):
            os.remove(arquivo)
        return False


os.makedirs("modelos", exist_ok=True)
for modelo in ["lite", "full", "heavy"]:
    print("modelo " + modelo)
    baixar(url.format(modelo), "modelos/pose_landmarker_" + modelo + ".task")

print("LSP")
os.makedirs("dados/lsp/images", exist_ok=True)
baixar(url_lsp + "joints.mat", "dados/lsp/joints.mat")

nomes = [f"images/im{i:04d}.jpg" for i in range(1, 2001)]
with ThreadPoolExecutor(16) as ex:
    ok = list(ex.map(lambda n: baixar(url_lsp + n, "dados/lsp/" + n), nomes))

print(f"{sum(ok)}/2000 imagens")
if not all(ok):
    print("algumas falharam, roda de novo")
