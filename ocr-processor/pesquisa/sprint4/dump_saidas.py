"""Sprint 4 - Evidencia textual: o que cada etapa produziu em placas escolhidas.

Uso: python3 dump_saidas.py  -> evidencias/saidas_exemplo.md
"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(BASE, "resultados", "teste")
CASOS = ["M-08_nominal.png", "B-04_desfoque.png", "M-09_reflexo_especular.png",
         "C-03_baixa_resolucao.png", "M-06_baixa_resolucao.png"]


def j(nome):
    with open(os.path.join(D, nome), encoding="utf-8") as f:
        return json.load(f)


def main():
    with open(os.path.join(BASE, "..", "sprint3", "dataset", "gabarito.json"), encoding="utf-8") as f:
        gab = json.load(f)
    B, B4, C4raw, R, Rr = j("leituras_B.json"), j("leituras_B4.json"), j("leituras_C4_raw.json"), j("leituras_R.json"), j("leituras_Rr.json")
    out = ["# Sprint 4 — saídas das etapas em cinco placas do teste", "",
           "Gerado por `dump_saidas.py` a partir de `resultados/teste/`. Para cada placa: gabarito, "
           "B (Sprint 3), B4 com diagnóstico e descartes, resposta bruta do multimodal (C4) e a decisão do roteamento.", ""]
    campos = ["codigo", "fabricante", "modelo", "serie", "campo_1", "campo_2", "campo_3"]
    for n in CASOS:
        g = gab[n]
        out += [f"## {n}", "", "| campo | gabarito | B (S3) | B4 | R | Rr | origem (Rr) |", "|---|---|---|---|---|---|---|"]
        for c in campos:
            rev = " (revisar)" if c in Rr[n].get("revisar", []) else ""
            out.append(f"| {c} | {g[c]} | {B[n]['campos'][c]} | {B4[n]['campos'][c]} | {R[n]['campos'][c]} | "
                       f"{Rr[n]['campos'][c]}{rev} | {Rr[n]['origem'][c]} |")
        d = B4[n]["diagnostico"]
        out += ["", f"- diagnóstico B4: nitidez {d['nitidez']}, saturação {d['saturacao']}, "
                    f"sem nitidez = {d['sem_nitidez']}; rota = **{R[n]['rota']}**"]
        if B4[n]["rejeitados"]:
            out.append("- descartes da B4: " + "; ".join(B4[n]["rejeitados"]))
        if n in C4raw:
            out += [f"- resposta bruta da C4 (id anônimo `{C4raw[n].get('id_anonimo', '')}`):", "",
                    "```json", C4raw[n]["resposta"], "```"]
        out.append("")
    with open(os.path.join(BASE, "evidencias", "saidas_exemplo.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("-> evidencias/saidas_exemplo.md")


if __name__ == "__main__":
    main()
