"""Sprint 4 - Conjunto de DESENVOLVIMENTO (dev), separado do teste.

Por que existe: o protocolo da Sprint 3 (ARCHITECTURE.md, secao 6) proibe
ajustar parametros olhando as 30 imagens de teste. A Sprint 4 parte dos erros
do teste para escolher O QUE atacar, mas COMO atacar (limiares, escalas,
prompts) e calibrado aqui, em placas que nao existem no teste:

- 60 placas novas (6 por condicao), com codigos, modelos, series e valores
  sorteados - nenhuma coincide com as 30 do teste;
- as mesmas 10 condicoes de degradacao, mas com parametros sorteados em
  torno dos da Sprint 3 (sigma do desfoque, escala, posicao do reflexo,
  semente do desgaste, angulo...). Assim um ajuste que so funcione para o
  reflexo exatamente na posicao do teste nao passa no dev.

O desenho da placa e reaproveitado de ../sprint3/gerar_dataset.py, sem
alteracao. Semente fixa (2026): o conjunto e reproduzido bit a bit.

Uso: python3 gerar_dev.py
"""
import json
import os
import random
import sys

import numpy as np
from PIL import Image, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "sprint3"))
import gerar_dataset as s3  # noqa: E402  (desenho da placa e perspectiva)

SEMENTE = 2026
DIR_DATA = os.path.join(BASE, "dataset_dev")
DIR_IMG = os.path.join(DIR_DATA, "imagens")

PREFIXO_SERIE = {"WEG": "WG", "SIEMENS": "SI", "ABB": "AB", "TOSHIBA": "TS",
                 "KSB": "KS", "GRUNDFOS": "GF", "SCHNEIDER": "SC", "SULZER": "SU",
                 "ATLASCOPCO": "AC", "INGERSOLL": "IR", "KAESER": "KA"}
FAB_POR_TIPO = {
    "M": ["WEG", "SIEMENS", "ABB", "TOSHIBA"],
    "B": ["KSB", "GRUNDFOS", "SCHNEIDER", "SULZER"],
    "C": ["ATLASCOPCO", "INGERSOLL", "KAESER"],
    "P": ["SCHNEIDER", "SIEMENS", "ABB"],
}


def sortear_ativo(rng, tipo, n):
    fab = rng.choice(FAB_POR_TIPO[tipo])
    letras = "ABCDEFGHKLMNPRSTUVWX"
    modelo = (rng.choice(letras) + rng.choice(letras + "0123456789")
              + "".join(rng.choice("0123456789") for _ in range(rng.randint(1, 3)))
              + ("".join(rng.choice(letras) for _ in range(rng.randint(0, 3)))))
    serie = PREFIXO_SERIE[fab] + str(rng.randint(2015, 2026)) + f"{rng.randint(0, 999999):06d}"
    if tipo == "M":
        kw = rng.choice([1.5, 3.0, 5.5, 7.5, 11.0, 15.0, 18.5, 22.0, 30.0, 37.0, 45.0, 55.0])
        v = rng.choice([220, 380, 440])
        i = round(kw * 1000 / (1.732 * v * rng.uniform(0.78, 0.9)), 1)
        nums = (f"{kw:.1f}", str(v), f"{i:.1f}")
    elif tipo == "B":
        nums = (f"{rng.choice([12, 17.5, 30, 45, 60, 85, 120, 150, 210, 330]):.1f}",
                f"{rng.uniform(2.0, 14.0):.1f}", str(rng.choice([1180, 1450, 1750, 2900, 3500])))
    elif tipo == "C":
        kw = rng.choice([11, 15, 22, 30, 37, 45, 55, 75, 90])
        nums = (f"{kw:.1f}", f"{rng.choice([7.0, 7.5, 8.0, 8.5, 9.0, 10.0, 13.0]):.1f}",
                f"{kw * rng.uniform(1.7, 2.8):.1f}")
    else:
        nums = (str(rng.choice([220, 380, 440, 690])), str(rng.choice([250, 400, 630, 800, 1250, 2000])),
                "IP" + rng.choice(["31", "42", "54", "55", "65"]))
    return (f"{tipo}-{n:02d}", fab, modelo, serie, *nums)


def sortear_params(rng, cond):
    p = dict(s3.PARAMS[cond])
    p["glare_pos"] = (rng.uniform(0.35, 0.7), rng.uniform(0.35, 0.6))
    p["desgaste_seed"] = rng.randint(0, 10_000)
    if cond == "desfoque":
        p["blur"] = rng.uniform(2.9, 3.8)
    elif cond == "baixa_resolucao":
        p["escala"] = rng.uniform(0.21, 0.30)
    elif cond == "rotacao":
        p["rot"] = rng.choice([-1, 1]) * rng.uniform(10, 20)
    elif cond == "perspectiva":
        p["persp"] = rng.uniform(0.18, 0.30)
    elif cond == "ruido_alto":
        p["ruido"] = rng.uniform(40, 55)
    elif cond == "baixo_contraste":
        p["contraste"] = rng.uniform(0.25, 0.38)
    return p


def degradar(img, p, nrng):
    """Mesma degradacao da Sprint 3, com posicao do reflexo e semente do
    desgaste parametrizadas (no teste elas sao fixas)."""
    arr = np.array(img).astype(np.float32)
    h, w = arr.shape[:2]
    if p["gradiente"]:
        arr += (np.linspace(-115, 95, w)[None, :] + np.linspace(-85, 70, h)[:, None])[:, :, None]
    if p["glare"]:
        yy, xx = np.mgrid[0:h, 0:w]
        cx, cy = w * p["glare_pos"][0], h * p["glare_pos"][1]
        sx, sy = w * 0.26, h * 0.30
        g = np.exp(-(((xx - cx) ** 2) / (2 * sx ** 2) + ((yy - cy) ** 2) / (2 * sy ** 2)))
        g = np.clip(g * 1.35, 0, 1)[:, :, None]
        arr = arr * (1 - g) + 255.0 * g
    if p["desgaste"]:
        r = np.random.RandomState(p["desgaste_seed"])
        for _ in range(16):
            x0, y0 = r.randint(20, w - 40), r.randint(20, h - 30)
            arr[y0:y0 + r.randint(4, 12), x0:x0 + r.randint(40, 150)] *= r.uniform(0.30, 0.7)
        for _ in range(7):
            x0, y0 = r.randint(20, w - 110), r.randint(20, h - 80)
            arr[y0:y0 + 62, x0:x0 + 100] = 0.35 * arr[y0:y0 + 62, x0:x0 + 100] + 0.65 * 210
    arr = (arr - 127.5) * p["contraste"] + 127.5
    if p["ruido"] > 0:
        arr += nrng.normal(0, p["ruido"], arr.shape)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if p["blur"] > 0:
        img = img.filter(ImageFilter.GaussianBlur(p["blur"]))
    if p["persp"] > 0:
        dx = p["persp"] * w
        coef = s3._coef_perspectiva([(dx, 0.05 * h), (w, 0), (w - dx, h), (0, 0.95 * h)],
                                    [(0, 0), (w, 0), (w, h), (0, h)])
        img = img.transform((w, h), Image.PERSPECTIVE, coef, Image.BICUBIC,
                            fillcolor=(215, 215, 210))
    if p["rot"] != 0:
        img = img.rotate(p["rot"], expand=True, resample=Image.BICUBIC, fillcolor=(215, 215, 210))
    if p["escala"] != 1.0:
        W, H = img.size
        img = img.resize((max(1, int(W * p["escala"])), max(1, int(H * p["escala"]))),
                         Image.BILINEAR).resize((W, H), Image.BICUBIC)
    return img


def main():
    rng = random.Random(SEMENTE)
    nrng = np.random.RandomState(SEMENTE)
    os.makedirs(DIR_IMG, exist_ok=True)
    teste = {a[3] for a in s3.ATIVOS}
    tipos = ["M"] * 20 + ["B"] * 16 + ["C"] * 12 + ["P"] * 12
    conds = [s3.CONDICOES[i % 10] for i in range(60)]
    rng.shuffle(conds)
    cont = {"M": 10, "B": 8, "C": 6, "P": 6}   # dev comeca apos os codigos do teste
    gab, meta = {}, []
    for tipo, cond in zip(tipos, conds):
        cont[tipo] += 1
        ativo = sortear_ativo(rng, tipo, cont[tipo])
        assert ativo[3] not in teste
        p = sortear_params(rng, cond)
        img = degradar(s3.desenhar_placa(*ativo), p, nrng)
        nome = f"{ativo[0]}_{cond}.png"
        img.save(os.path.join(DIR_IMG, nome))
        cod, fab, mod, ser, c1, c2, c3 = ativo
        gab[nome] = {"codigo": cod, "fabricante": fab, "modelo": mod, "serie": ser,
                     "campo_1": c1, "campo_2": c2, "campo_3": c3,
                     "tipo": s3.TIPOS[tipo], "condicao": cond}
        meta.append((nome, cod, s3.TIPOS[tipo], cond))
    with open(os.path.join(DIR_DATA, "gabarito.json"), "w", encoding="utf-8") as f:
        json.dump(gab, f, ensure_ascii=False, indent=2)
    with open(os.path.join(DIR_DATA, "metadata.csv"), "w", encoding="utf-8") as f:
        f.write("arquivo,codigo,tipo,condicao\n")
        for linha in meta:
            f.write(",".join(linha) + "\n")
    print(f"{len(gab)} imagens de desenvolvimento em {os.path.relpath(DIR_IMG, BASE)}")


if __name__ == "__main__":
    main()
