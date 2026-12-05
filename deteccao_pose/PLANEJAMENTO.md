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

| Luisa (núcleo e aplicação) | Julia (dados e avaliação) |
|---|---|
| `pose.py` | Download do LSP e leitor das anotações, com o mapeamento dos 14 pontos do LSP para os índices do MediaPipe |
| `geometria.py` | `avaliacao.py`: PCK |
| `desenho.py` | `avaliacao.py`: FPS e robustez sintética |
| `contador.py` | Gráficos e tabelas dos resultados |
| `main.py` (integração) | |

Cada uma mexe em arquivos diferentes, o que evita conflito no git.

## Cronograma

| Etapa | Luisa | Julia |
|---|---|---|
| **1. Setup** | Instalar o `mediapipe`, baixar os modelos, `pose.py` funcionando numa imagem, publicar a interface | Baixar o LSP e escrever o leitor das anotações com o mapeamento |
| **2. Base** | `geometria.py` e `desenho.py` | PCK no LSP |
| **3. Aplicação e testes** | Gravar os 2 vídeos e fazer o `contador.py` (ajustar os limiares) | Robustez sintética e FPS dos 3 modelos, com gráficos |
| **4. Integração** | `main.py` com tudo integrado, métricas do contador | Consolidar os resultados da avaliação em `resultados/` |
| **5. Revisão e entrega** | Revisão cruzada (cada uma testa o código da outra), entrega | |

**Pontos de controle:**
- **Fim da etapa 2:** esqueleto aparecendo na webcam.
- **Fim da etapa 4:** código congelado, só correção de bug depois disso.

## Riscos

- **Instalação do `mediapipe` no Python 3.12/Windows:** testar logo na etapa 1. Se der problema, usar um venv com Python 3.11.
- **Ângulo da câmera nos vídeos:** gravar de lado para o agachamento e de frente para a rosca, senão os limiares do contador não funcionam.
- **Mapeamento LSP → MediaPipe:** o LSP tem pontos que o MediaPipe não tem, como pescoço e topo da cabeça. Avaliar só as 12 articulações em comum (ombros, cotovelos, punhos, quadris, joelhos, tornozelos).
