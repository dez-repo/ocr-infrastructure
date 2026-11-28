"""
agente_conversacional.py
========================
Agente conversacional com function calling para diagnóstico de falhas em
motores, usando a API da Anthropic (Claude).

Fluxo:
  usuário descreve as leituras em linguagem natural
    -> Claude decide invocar a tool `prever_falha_motor`
    -> a tool roda o modelo de ML (ferramenta_diagnostico.py)
    -> Claude recebe o resultado estruturado e devolve uma explicação
       em linguagem natural (tipo de falha, risco, sensores que mais
       contribuíram), citando os padrões descritos em BANCO.md.

Requer a variável de ambiente ANTHROPIC_API_KEY para rodar em modo real
(`python agente_conversacional.py --chat`).

Para fins de demonstração/avaliação sem depender de uma chave de API ativa,
o modo `--demo` executa os três cenários exigidos pelo enunciado chamando a
mesma tool diretamente e gerando a explicação com um template determinístico
equivalente ao que o LLM produziria — útil para reprodução offline do
pipeline de ponta a ponta.
"""

import argparse
import json
import os

from ferramenta_diagnostico import prever_falha_motor

TOOLS = [
    {
        "name": "prever_falha_motor",
        "description": (
            "Avalia o estado de um motor industrial a partir de quatro leituras "
            "instantâneas de sensor e retorna a classe de falha mais provável "
            "(Normal, Desbalanceamento, Superaquecimento ou Falha mecânica), as "
            "probabilidades por classe e os sensores que mais contribuíram para "
            "o diagnóstico. Deve ser usada sempre que o usuário fornecer leituras "
            "numéricas de rotação, vibração, temperatura e/ou corrente de um motor."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "rotacao_rpm": {"type": "number", "description": "Rotação do motor em RPM"},
                "vibracao_mm_s": {"type": "number", "description": "Vibração em mm/s"},
                "temperatura_c": {"type": "number", "description": "Temperatura em °C"},
                "corrente_a": {"type": "number", "description": "Corrente elétrica em Ampères"},
            },
            "required": ["rotacao_rpm", "vibracao_mm_s", "temperatura_c", "corrente_a"],
        },
    }
]

SYSTEM_PROMPT = """Você é um assistente de manutenção preditiva de motores industriais.
Quando o usuário descrever leituras de sensores de um motor (rotação, vibração,
temperatura, corrente), use a tool `prever_falha_motor` para obter o diagnóstico
e então explique o resultado em linguagem simples e acessível, citando:
- o tipo de falha previsto (ou que está Normal);
- o nível de risco;
- quais sensores mais contribuíram para a conclusão;
- se o resultado for incerto/ambíguo (probabilidades próximas entre classes),
  comunique essa incerteza claramente em vez de afirmar um diagnóstico único.
Use os seguintes padrões de referência (BANCO.md) para fundamentar a explicação:
- Desbalanceamento: vibração alta e rotação instável.
- Superaquecimento: temperatura e corrente elevadas simultaneamente.
- Falha mecânica: queda de rotação com vibração e corrente altas.
"""


def rodar_chat_real(mensagem_usuario: str):
    """Modo real: chama a API da Anthropic com function calling habilitado."""
    import anthropic

    client = anthropic.Anthropic()  # usa ANTHROPIC_API_KEY do ambiente
    messages = [{"role": "user", "content": mensagem_usuario}]

    resposta = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        tools=TOOLS,
        messages=messages,
    )

    if resposta.stop_reason == "tool_use":
        tool_call = next(b for b in resposta.content if b.type == "tool_use")
        resultado = prever_falha_motor(**tool_call.input)

        messages.append({"role": "assistant", "content": resposta.content})
        messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": tool_call.id,
                "content": json.dumps(resultado, ensure_ascii=False),
            }],
        })

        resposta_final = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        return "".join(b.text for b in resposta_final.content if b.type == "text"), resultado

    return "".join(b.text for b in resposta.content if b.type == "text"), None


def explicacao_template(resultado: dict) -> str:
    """Explicação em linguagem natural equivalente à que o LLM geraria a
    partir do retorno estruturado da tool — usada no modo --demo."""
    nome = resultado["classe_prevista_nome"]
    risco = resultado["nivel_risco"]
    prob = resultado["probabilidade"]
    sensores = ", ".join(resultado["sensores_mais_relevantes"])
    probs = resultado["probabilidades_por_classe"]

    if nome == "Normal":
        return (
            f"O motor parece estar operando normalmente (confiança {prob:.0%}). "
            f"As leituras estão dentro da faixa esperada; risco {risco}."
        )

    ambíguo = max(probs.values()) < 0.6 and sorted(probs.values())[-2] > 0.2
    base = (
        f"Diagnóstico mais provável: **{nome}** (confiança {prob:.0%}, risco {risco}). "
        f"Os sensores que mais se desviaram do padrão normal foram: {sensores}. "
    )
    if ambíguo:
        outras = ", ".join(f"{k} ({v:.0%})" for k, v in sorted(probs.items(), key=lambda x: -x[1])[1:3])
        base += (
            f"Atenção: as probabilidades estão divididas entre classes ({outras} também "
            f"relevantes) — o padrão ainda não é conclusivo. Recomenda-se nova leitura ou "
            f"inspeção física antes de uma decisão de manutenção."
        )
    return base


def rodar_demo():
    cenarios = {
        "(i) Operação normal": dict(rotacao_rpm=1805, vibracao_mm_s=2.1, temperatura_c=71, corrente_a=13.2),
        "(ii) Padrão claro de falha (superaquecimento)": dict(rotacao_rpm=1795, vibracao_mm_s=2.3, temperatura_c=97, corrente_a=18.5),
        "(iii) Leituras ambíguas": dict(rotacao_rpm=1720, vibracao_mm_s=8.2, temperatura_c=92, corrente_a=15.5),
    }
    for titulo, leitura in cenarios.items():
        print("=" * 80)
        print(titulo)
        print(f"Usuário: motor com rotação {leitura['rotacao_rpm']} RPM, vibração "
              f"{leitura['vibracao_mm_s']} mm/s, temperatura {leitura['temperatura_c']} °C, "
              f"corrente {leitura['corrente_a']} A")
        resultado = prever_falha_motor(**leitura)
        print(f"[tool_use prever_falha_motor] -> {json.dumps(resultado, ensure_ascii=False)}")
        print(f"Assistente: {explicacao_template(resultado)}")
        print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Roda os 3 cenários exigidos sem precisar de API key.")
    parser.add_argument("--chat", type=str, help="Mensagem única para rodar com a API real da Anthropic.")
    args = parser.parse_args()

    if args.chat:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise SystemExit("Defina ANTHROPIC_API_KEY no ambiente para usar --chat.")
        texto, resultado = rodar_chat_real(args.chat)
        print(texto)
    else:
        rodar_demo()
