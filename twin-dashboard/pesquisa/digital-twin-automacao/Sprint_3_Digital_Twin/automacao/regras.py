"""Motor de regras para diagnóstico operacional."""

def avaliar_sensores(sensores, limites):
    eventos = []
    status = "NORMAL"

    def evento(nivel, parametro, valor, limite, mensagem, acao):
        return {
            "ativo_id": sensores["ativo_id"],
            "timestamp": sensores["timestamp"],
            "nivel": nivel,
            "parametro": parametro,
            "valor": valor,
            "limite": limite,
            "mensagem": mensagem,
            "acao_sugerida": acao
        }

    temperatura = sensores["temperatura_c"]
    if temperatura >= limites["temperatura_operacao_max_c"]:
        status = "CRITICO"
        eventos.append(evento(
            "CRITICO", "temperatura_c", temperatura,
            limites["temperatura_operacao_max_c"],
            "Temperatura acima do limite máximo de operação.",
            "Interromper ou reduzir a operação conforme procedimento e inspecionar refrigeração."
        ))
    elif temperatura >= limites["temperatura_alerta_c"]:
        status = "ALERTA"
        eventos.append(evento(
            "ALERTA", "temperatura_c", temperatura,
            limites["temperatura_alerta_c"],
            "Temperatura acima do limite de alerta.",
            "Verificar ventilação, carga e tendência de temperatura."
        ))

    vibracao = sensores["vibracao_mm_s"]
    if vibracao >= limites["vibracao_critica_mm_s"]:
        status = "CRITICO"
        eventos.append(evento(
            "CRITICO", "vibracao_mm_s", vibracao,
            limites["vibracao_critica_mm_s"],
            "Vibração acima do limite crítico.",
            "Programar parada segura e realizar inspeção mecânica de rolamentos e alinhamento."
        ))
    elif vibracao >= limites["vibracao_alerta_mm_s"]:
        if status != "CRITICO":
            status = "ALERTA"
        eventos.append(evento(
            "ALERTA", "vibracao_mm_s", vibracao,
            limites["vibracao_alerta_mm_s"],
            "Vibração acima do limite de alerta.",
            "Inspecionar alinhamento, fixação e rolamentos."
        ))

    corrente = sensores["corrente_a"]
    if corrente > limites["corrente_maxima_a"]:
        status = "CRITICO"
        eventos.append(evento(
            "CRITICO", "corrente_a", corrente,
            limites["corrente_maxima_a"],
            "Corrente acima do limite máximo.",
            "Verificar sobrecarga, alimentação elétrica e condições do motor."
        ))

    eficiencia = sensores["eficiencia_percent"]
    if eficiencia < limites["eficiencia_nominal_percent"] - 3:
        if status == "NORMAL":
            status = "ALERTA"
        eventos.append(evento(
            "ALERTA", "eficiencia_percent", eficiencia,
            limites["eficiencia_nominal_percent"] - 3,
            "Eficiência abaixo da faixa esperada.",
            "Investigar carga, perdas elétricas e condições de operação."
        ))

    return status, eventos
