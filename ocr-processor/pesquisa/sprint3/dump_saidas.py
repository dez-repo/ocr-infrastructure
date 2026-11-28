"""Sprint 3 - Evidencia textual: saidas brutas geradas pelos prototipos.

Escreve evidencias/saidas_exemplo.md com, para cada imagem escolhida:
  - o texto bruto que cada abordagem produziu
  - o JSON de 7 campos que cada abordagem devolveu
  - o gabarito e o placar campo a campo
"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(BASE, "resultados")
EVID = os.path.join(BASE, "evidencias")
os.makedirs(EVID, exist_ok=True)

CAMPOS = ["codigo", "fabricante", "modelo", "serie", "campo_1", "campo_2", "campo_3"]

EXEMPLOS = [
    ("M-08_nominal.png", "melhor caso: as tres abordagens acertam tudo"),
    ("B-01_perspectiva.png", "foto de lado: o baseline colapsa, o pipeline hibrido retifica"),
    ("M-09_reflexo_especular.png", "reflexo apaga o codigo: B e C se abstem, A inventa 'M-C'"),
    ("B-07_desgaste_oclusao.png", "oclusao severa: B entrega numero de serie errado, C acerta"),
    ("C-03_baixa_resolucao.png", "baixa resolucao: unico erro de digito do multimodal"),
]

gab = json.load(open(os.path.join(BASE, "dataset", "gabarito.json"), encoding="utf-8"))
leit = {a: json.load(open(os.path.join(RES, f"leituras_{a}.json"), encoding="utf-8"))
        for a in "ABC"}


def norm(v):
    v = str(v).upper().strip()
    out = "".join(c for c in v if c.isalnum() or c == ".")
    if out.replace(".", "").isdigit() and "." in out:
        out = out.rstrip("0").rstrip(".")
    return out


linhas = [
    "# Evidências de execução — saídas geradas pelos protótipos",
    "",
    "Saída bruta e saída estruturada das três abordagens, para cinco imagens do",
    "conjunto de teste escolhidas por serem representativas. Gerado por",
    "`dump_saidas.py` a partir de `resultados/leituras_*.json`.",
    "",
    "Legenda do placar: `OK` campo correto · `VAZIO` abstenção · `ERRO` valor errado entregue.",
    "",
]

for nome, motivo in EXEMPLOS:
    gt = gab[nome]
    linhas += [f"---", "", f"## {nome}", "",
               f"**Condição:** {gt['condicao'].replace('_', ' ')} · **Ativo:** {gt['codigo']} ({gt['tipo']})",
               "", f"*{motivo}*", "", "### Placar campo a campo", "",
               "| campo | esperado | A | B | C |", "|---|---|---|---|---|"]
    for c in CAMPOS:
        cel = []
        for a in "ABC":
            v = leit[a][nome]["campos"].get(c, "")
            if norm(v) == norm(gt[c]):
                cel.append(f"`{v}` OK")
            elif not v:
                cel.append("— VAZIO")
            else:
                cel.append(f"`{v}` ERRO")
        linhas.append(f"| {c} | `{gt[c]}` | {cel[0]} | {cel[1]} | {cel[2]} |")

    for a, rot in [("A", "A — baseline Sprint 2 (Tesseract psm 6)"),
                   ("B", "B — pipeline híbrido (9 leituras + fusão)"),
                   ("C", "C — LLM multimodal")]:
        r = leit[a][nome]
        linhas += ["", f"### Saída da abordagem {rot}", ""]
        if a != "C":
            linhas.append(f"Tempo: {r['tempo_s']} s")
        linhas += ["", "Texto bruto devolvido pelo motor de leitura:", "", "```"]
        bruto = r["texto_bruto"].strip()
        if a == "B":  # o ensemble gera 9 blocos; mostramos os dois primeiros
            blocos = bruto.split("### ")
            bruto = "### " + "### ".join(blocos[1:3]) + "\n[... mais 7 variantes no leituras_B.json ...]"
        linhas += [bruto, "```", "",
                   "Registro estruturado devolvido (contrato de 7 campos):", "", "```json",
                   json.dumps(r["campos"], ensure_ascii=False, indent=2), "```", ""]

with open(os.path.join(EVID, "saidas_exemplo.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(linhas) + "\n")
print(f"evidencias/saidas_exemplo.md — {len(linhas)} linhas, {len(EXEMPLOS)} imagens")
