"""Sprint 3 - Abordagem C: leitura das placas por LLM multimodal.

Ver doc/ARCHITECTURE.md secoes 5 e 7.4.

Dois modos, com o MESMO prompt e o MESMO parser:

  --modo api     chama a API multimodal da Anthropic (requer ANTHROPIC_API_KEY)
  --modo sessao  consome resultados/leituras_C_raw.json, produzido por um
                 assistente multimodal que recebeu exatamente o PROMPT abaixo,
                 uma imagem por vez. E o modo usado na entrega, por nao haver
                 chave de API disponivel.

Saida: resultados/leituras_C.json, no contrato 4.3.
"""
import argparse
import base64
import json
import os
import re
import time

BASE = os.path.dirname(os.path.abspath(__file__))
DIR_IMG = os.path.join(BASE, "dataset", "imagens")
DIR_RES = os.path.join(BASE, "resultados")
os.makedirs(DIR_RES, exist_ok=True)

CAMPOS = ["codigo", "fabricante", "modelo", "serie",
          "campo_1", "campo_2", "campo_3"]

# --------------------------------------------------------------------------
# PROMPT UNICO - identico nos dois modos
# --------------------------------------------------------------------------
PROMPT = """Voce e um sistema de leitura de placas de identificacao de ativos
industriais. A imagem e a foto de uma placa (motor eletrico, bomba centrifuga,
compressor de ar ou painel eletrico) e pode estar degradada: reflexo, desfoque,
baixa resolucao, ruido, angulo, iluminacao irregular ou desgaste.

Extraia EXATAMENTE estes sete campos e responda SOMENTE com um objeto JSON,
sem texto em volta e sem blocos de codigo:

{
  "codigo":     "codigo do ativo, formato LETRA-NN (ex.: M-01, B-03, C-02, P-05)",
  "fabricante": "nome do fabricante em CAIXA ALTA, sem espacos (ex.: ATLASCOPCO)",
  "modelo":     "modelo, alfanumerico em caixa alta, sem espacos",
  "serie":      "numero de serie: 2 letras seguidas de 10 digitos",
  "campo_1":    "1o valor numerico da placa, so o numero, sem unidade",
  "campo_2":    "2o valor numerico da placa, so o numero, sem unidade",
  "campo_3":    "3o valor numerico da placa, so o numero, sem unidade"
}

Os tres campos numericos seguem a ordem em que aparecem na placa:
  motor eletrico    -> potencia (kW), tensao (V), corrente (A)
  bomba centrifuga  -> vazao (m3/h), pressao (bar), rotacao (rpm)
  compressor de ar  -> potencia (kW), pressao maxima (bar), vazao (l/s)
  painel eletrico   -> tensao (V), corrente nominal (A), grau IP (ex.: IP54)

Regras:
- Transcreva o que voce consegue LER na imagem. Nao invente valores.
- Se um campo estiver ilegivel ou coberto, devolva string vazia "".
- Nao complete valores parcialmente visiveis por adivinhacao."""

MODELO_API = "claude-sonnet-4-5"


def parse_resposta(texto):
    """Parser unico das duas vias: extrai o JSON e normaliza os sete campos."""
    m = re.search(r"\{.*\}", texto, re.S)
    if not m:
        return {c: "" for c in CAMPOS}
    try:
        bruto = json.loads(m.group(0))
    except json.JSONDecodeError:
        return {c: "" for c in CAMPOS}
    saida = {}
    for c in CAMPOS:
        v = bruto.get(c, "")
        v = "" if v is None else str(v).strip()
        saida[c] = v
    return saida


def rodar_api():
    import anthropic
    cli = anthropic.Anthropic()
    saida = {}
    for nome in sorted(os.listdir(DIR_IMG)):
        t0 = time.time()
        with open(os.path.join(DIR_IMG, nome), "rb") as f:
            b64 = base64.standard_b64encode(f.read()).decode()
        msg = cli.messages.create(
            model=MODELO_API, max_tokens=400,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64",
                                             "media_type": "image/png", "data": b64}},
                {"type": "text", "text": PROMPT}]}])
        texto = msg.content[0].text
        saida[nome] = {"campos": parse_resposta(texto), "texto_bruto": texto,
                       "tempo_s": round(time.time() - t0, 3)}
        print(f"[C] {nome}: {saida[nome]['campos']['codigo']}", flush=True)
    return saida


def rodar_sessao():
    caminho = os.path.join(DIR_RES, "leituras_C_raw.json")
    with open(caminho, encoding="utf-8") as f:
        bruto = json.load(f)
    saida = {}
    for nome in sorted(os.listdir(DIR_IMG)):
        reg = bruto.get(nome, {})
        texto = reg if isinstance(reg, str) else json.dumps(reg.get("resposta", reg))
        saida[nome] = {"campos": parse_resposta(texto), "texto_bruto": texto,
                       "tempo_s": reg.get("tempo_s", float("nan"))
                       if isinstance(reg, dict) else float("nan")}
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=["api", "sessao"], default="sessao")
    args = ap.parse_args()
    res = rodar_api() if args.modo == "api" else rodar_sessao()
    with open(os.path.join(DIR_RES, "leituras_C.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(f"-> resultados/leituras_C.json ({len(res)} imagens, modo {args.modo})")
