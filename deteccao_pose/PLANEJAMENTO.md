# Plano de implementação: detecção de pose com MediaPipe

## Objetivo

Usar o **MediaPipe Pose Landmarker** só para extrair os 33 keypoints. O resto é implementado pela dupla: desenho do esqueleto, cálculo de ângulos, suavização, contador de repetições e uma avaliação quantitativa num dataset público.

## Escopo técnico

1. **Extração:** um wrapper do `PoseLandmarker` (imagem, vídeo e webcam) que devolve um array NumPy `(33, 4)` com `x_px, y_px, z, visibility`. Dá para escolher entre os modelos lite, full e heavy.
2. **Desenho:** esqueleto feito à mão com OpenCV, ângulos escritos ao lado das articulações e um HUD com FPS e contagem. Pontos com visibilidade baixa não são desenhados.
3. **Geometria:**
   - ângulo da articulação: `θ = arccos( (BA·BC) / (|BA||BC|) )`, com B sendo a articulação do meio (por exemplo, o joelho entre quadril e tornozelo);
   - média exponencial para suavizar os ângulos ao longo dos quadros.
4. **Contador de repetições:** máquina de estados com histerese, para agachamento e rosca de bíceps. Exemplo do agachamento: a repetição conta quando o ângulo do joelho passa de `> 160°` para `< 90°` e volta. São dois limiares em vez de um, para a tremedeira não gerar contagens falsas.
5. **Avaliação:**
   - **PCK@0.2 no LSP** (Leeds Sports Pose, dataset já anotado com 14 articulações). Um ponto conta como correto se o erro for menor que 0,2 × o tamanho do tronco.
   - **FPS** dos modelos lite, full e heavy.
   - **Robustez sintética** sobre as imagens do LSP: ruído gaussiano, sal-e-pimenta, escurecimento (gamma) e oclusão (retângulo preto). Gráfico do PCK em função da intensidade de cada perturbação.
   - **Acerto do contador** nos 2 vídeos, comparado com o número de repetições combinado antes de gravar.

## Estrutura de arquivos

```
deteccao_pose/
├── modelos/        # pose_landmarker_{lite,full,heavy}.task
├── dados/lsp/      # dataset LSP
├── dados/videos/   # agachamento.mp4, rosca.mp4
├── pose.py         # wrapper MediaPipe → np.ndarray (33,4)
├── geometria.py    # ângulos + média exponencial
├── desenho.py      # esqueleto e HUD
├── contador.py     # máquina de estados com histerese
├── avaliacao.py    # PCK, FPS, robustez → gráficos em resultados/
├── main.py         # CLI: --modo imagem|video|webcam --exercicio agachamento|rosca
└── resultados/     # gráficos, imagens e vídeos processados
```

**Interface combinada** (definir antes de dividir o trabalho):

```python
# pose.py
def detectar(frame_bgr) -> np.ndarray | None   # (33,4): x_px, y_px, z, vis
OMBRO_E, OMBRO_D, COTOVELO_E, ... = 11, 12, 13, ...
CONEXOES = [(11,13), (13,15), ...]
```

## Divisão

O trabalho é dividido em duas partes sequenciais do pipeline. Só há **uma passagem de bastão** entre elas.

| Parte 1 (inicial): detecção e base | Parte 2 (final): aplicação e avaliação |
|---|---|
| **Luisa** | **Julia** |
| Setup: instalar o `mediapipe` e baixar os modelos | Gravar os 2 vídeos |
| `pose.py` (imagem, vídeo e webcam) | `contador.py` |
| `geometria.py` (ângulos e média exponencial) | `avaliacao.py`: robustez sintética e FPS |
| `desenho.py` | `main.py` (integração final) |
| Leitor do LSP e mapeamento para o MediaPipe | Gráficos e tabelas dos resultados |
| `avaliacao.py`: função de PCK | |

**Entrega da Parte 1 → Parte 2:** `detectar()`, `angulo()`, `desenhar()`, `carregar_lsp()` e `pck()` funcionando e testados. A partir daí a Parte 2 só usa essas funções, sem precisar alterá-las.

**Enquanto a Parte 1 não fica pronta**, a Julia já pode gravar os vídeos e escrever a máquina de estados do `contador.py`, que só recebe uma sequência de ângulos e não depende do MediaPipe.

## Cronograma

| Etapa | Luisa (Parte 1) | Julia (Parte 2) |
|---|---|---|
| **1** | Setup e `pose.py` funcionando | Gravar os vídeos, estrutura da máquina de estados do `contador.py` |
| **2** | `geometria.py` e `desenho.py` | Testar o `contador.py` com sequências de ângulos sintéticas |
| **3** | Leitor do LSP e `pck()` → **entrega da Parte 1** | |
| **4** | Apoio e correção de bugs da Parte 1 | Ajustar os limiares do contador nos vídeos, robustez e FPS |
| **5** | | `main.py` integrado, gráficos e resultados |
| **6** | Revisão cruzada (cada uma testa o código da outra) e entrega | |

**Pontos de controle:**
- **Fim da etapa 3:** Parte 1 entregue (esqueleto aparecendo na webcam e PCK calculado no LSP).
- **Fim da etapa 5:** código congelado, só correção de bug depois disso.

## Riscos

- **Instalação do `mediapipe` no Python 3.12/Windows:** testar logo na etapa 1. Se der problema, usar um venv com Python 3.11.
- **Ângulo da câmera nos vídeos:** gravar de lado para o agachamento e de frente para a rosca, senão os limiares do contador não funcionam.
- **Mapeamento LSP → MediaPipe:** o LSP tem pontos que o MediaPipe não tem, como pescoço e topo da cabeça. Avaliar só as 12 articulações em comum (ombros, cotovelos, punhos, quadris, joelhos, tornozelos).
