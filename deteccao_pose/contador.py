from pose import JOELHO_E


CONFIG_EXERCICIO = {
    "agachamento": {
        "articulacao": JOELHO_E,
        "limiar_inferior": 90,
        "limiar_superior": 160,
    }
}


def criar_contador(exercicio, frames_confirmacao=2):
    if exercicio not in CONFIG_EXERCICIO:
        raise ValueError(f"Exercício desconhecido: {exercicio}")

    if frames_confirmacao <1:
        raise ValueError(f"'num_frames' deve ser positivo")

    config = CONFIG_EXERCICIO[exercicio]

    return {
        "exercicio": exercicio,
        "articulacao": config["articulacao"],
        "limiar_inferior": config["limiar_inferior"],
        "limiar_superior": config["limiar_superior"],
        "estado": "AGUARDANDO",
        "contagem": 0,
        "frames_confirmacao": frames_confirmacao,
        "candidato": None,
        "frames_candidato": 0
    }


def resertar_contador(contador):
    contador["estado"] = "AGUARDANDO"
    contador["contagem"] = 0
    contador["candidato"] = None
    contador["frames_candidato"] = 0


def confirmar_transicao(contador, candidato):
    if candidato == contador["candidato"]:
        contador["frames_candidato"] += 1
    else:
        contador["candidato"] = candidato
        contador["frames_candidato"] = 1

    if contador["frames_candidato"] < contador["frames_confirmacao"]:
        return False

    contador["candidato"] = None
    contador["frames_candidato"] = 0

    return True


# COMO O CONTADOR DETECTA O MOVIMENTO (maquina de estados):
# 1. AGUARDANDO: posição inicial
# 2. PRONTO: posição estendida -> angulo >= limiar_superior
# 3. EXECUTANDO: flexão -> angulo <= limiar_inferior
# 4. Retorna ao estado inicial e incrementa o contador
def atualizar_contador(contador, angulos):
    articulacao = contador["articulacao"]
    angulo = angulos.get(articulacao)

    if angulo is None:
        contador["candidato"] = None
        contador["frames_candidato"] = 0
        return contador["contagem"]

    inf = contador["limiar_inferior"]
    sup = contador["limiar_superior"]

    estado = contador["estado"]

    if estado == "AGUARDANDO":
        if angulo >= sup:
            if confirmar_transicao(contador, "PRONTO"):
                contador["estado"] = "PRONTO"
        else:
            contador["candidato"] = None
            contador["frames_candidato"] = 0

    elif estado == "PRONTO":
        if angulo <= inf:
            if confirmar_transicao(contador, "EXECUTANDO"):
                contador["estado"] = "EXECUTANDO"
        else:
            contador["candidato"] = None
            contador["frames_candidato"] = 0

    elif estado == "EXECUTANDO":
        if angulo >= sup:
            if confirmar_transicao(contador, "PRONTO"):
                contador["contagem"] += 1 # 1 ciclo completo de movimento
                contador["estado"] = "PRONTO"
        else:
            contador["candidato"] = None
            contador["frames_candidato"] = 0

    return contador["contagem"]


def obter_contagem(contador):
    return contador["contagem"]


# TESTE
if __name__ == "__main__":
    contador = criar_contador("agachamento")

    movimento = [175, 175, 140, 110, 85, 85, 120, 150, 170, 170, 140, 110, 80, 80, 120, 150, 175, 175]

    for angulo in movimento:
        atualizar_contador(contador, {25:angulo})

        print(
            f"Angulo: {angulo} | "
            f"Estado: {contador['estado']} | "
            f"Repeticoes: {contador['contagem']}"
        )

    assert obter_contagem(contador) == 2