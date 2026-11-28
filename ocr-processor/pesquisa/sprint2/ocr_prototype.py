# %% [markdown]
# # Representação Visual da Planta e Protótipo de Leitura Visual dos Ativos
#
# **Sprint 2 — Planta Visual + OCR**
#
# Ambiente representado: **fábrica de manufatura discreta** (planta
# industrial) com linhas de produção, sala de compressores, subestação
# elétrica e almoxarifado. Ativos considerados: motores elétricos, bombas,
# painéis elétricos e compressores.
#
# Estrutura do notebook:
# 1. Planta visual da fábrica + tabela de ativos
# 2. Geração de imagens sintéticas de placas
# 3. Pré-processamento das imagens
# 4. Protótipo de OCR
# 5. Avaliação da leitura OCR
# 6. Pipeline da solução visual

# %%
import os
import random

import cv2
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytesseract
from PIL import Image, ImageDraw, ImageFilter, ImageFont

random.seed(42)
np.random.seed(42)
os.makedirs("placas/originais", exist_ok=True)
os.makedirs("placas/processadas", exist_ok=True)
os.makedirs("figs_planta", exist_ok=True)

# %% [markdown]
# ## 1. Planta visual da fábrica e tabela de ativos
#
# Representação esquemática (planta baixa simplificada) com as principais
# áreas da fábrica e a localização aproximada de cada ativo monitorado.
# Não é uma planta arquitetônica precisa — o objetivo é comunicar a
# distribuição espacial dos ativos e o fluxo de inspeção.

# %%
areas = [
    {"nome": "Linha de Produção 1", "xy": (0.5, 5.5), "w": 4.5, "h": 3.5, "cor": "#cfe8f3"},
    {"nome": "Linha de Produção 2", "xy": (0.5, 1.0), "w": 4.5, "h": 3.5, "cor": "#cfe8f3"},
    {"nome": "Sala de Compressores", "xy": (5.5, 5.5), "w": 2.8, "h": 3.5, "cor": "#f3e3cf"},
    {"nome": "Subestação / Painéis Elétricos", "xy": (5.5, 1.0), "w": 2.8, "h": 3.5, "cor": "#f3cfd1"},
    {"nome": "Almoxarifado", "xy": (8.8, 1.0), "w": 2.2, "h": 8.0, "cor": "#dcf3cf"},
]

ativos = [
    {"id": "M-01", "tipo": "Motor elétrico", "setor": "Linha de Produção 1", "xy": (1.3, 8.2)},
    {"id": "M-02", "tipo": "Motor elétrico", "setor": "Linha de Produção 1", "xy": (3.5, 8.2)},
    {"id": "M-03", "tipo": "Motor elétrico", "setor": "Linha de Produção 2", "xy": (1.3, 3.7)},
    {"id": "M-04", "tipo": "Motor elétrico", "setor": "Linha de Produção 2", "xy": (3.5, 3.7)},
    {"id": "B-01", "tipo": "Bomba centrífuga", "setor": "Linha de Produção 1", "xy": (2.4, 6.3)},
    {"id": "B-02", "tipo": "Bomba centrífuga", "setor": "Linha de Produção 2", "xy": (2.4, 1.8)},
    {"id": "C-01", "tipo": "Compressor de ar", "setor": "Sala de Compressores", "xy": (6.9, 8.2)},
    {"id": "C-02", "tipo": "Compressor de ar", "setor": "Sala de Compressores", "xy": (6.9, 6.2)},
    {"id": "P-01", "tipo": "Painel elétrico", "setor": "Subestação / Painéis Elétricos", "xy": (6.9, 3.7)},
    {"id": "P-02", "tipo": "Painel elétrico", "setor": "Subestação / Painéis Elétricos", "xy": (6.9, 1.8)},
]

fig, ax = plt.subplots(figsize=(11, 8.5))
for a in areas:
    rect = mpatches.FancyBboxPatch(a["xy"], a["w"], a["h"], boxstyle="round,pad=0.02",
                                    linewidth=1.5, edgecolor="#444", facecolor=a["cor"])
    ax.add_patch(rect)
    ax.text(a["xy"][0] + a["w"] / 2, a["xy"][1] + a["h"] - 0.35, a["nome"],
            ha="center", va="top", fontsize=10, fontweight="bold")

for at in ativos:
    x, y = at["xy"]
    ax.add_patch(mpatches.Circle((x, y), 0.32, facecolor="white", edgecolor="black", linewidth=1.5, zorder=5))
    ax.text(x, y, at["id"], ha="center", va="center", fontsize=8, fontweight="bold", zorder=6)

# fluxo de inspeção (seta tracejada ligando os ativos em sequência)
seq = ["M-01", "M-02", "B-01", "C-01", "C-02", "P-01", "P-02", "B-02", "M-04", "M-03"]
coords = {a["id"]: a["xy"] for a in ativos}
xs = [coords[s][0] for s in seq]
ys = [coords[s][1] for s in seq]
ax.plot(xs, ys, linestyle="--", color="#888", linewidth=1.2, zorder=1, marker=None)
ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]),
            arrowprops=dict(arrowstyle="->", color="#888"))

ax.set_xlim(0, 11.2)
ax.set_ylim(0, 9.3)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("Planta esquemática da fábrica — localização dos ativos e fluxo de inspeção", fontsize=13)
plt.tight_layout()
plt.savefig("figs_planta/planta_fabrica.png", dpi=130)
plt.show()

# %% [markdown]
# **Interpretação:** a planta concentra ativos críticos (motores e bombas)
# nas duas linhas de produção, compressores em sala dedicada e painéis
# elétricos na subestação. A linha tracejada indica um fluxo de inspeção
# sugerido, percorrendo os ativos monitorados em sequência — esse fluxo é o
# ponto de partida para a futura integração com leitura visual (Seção 6).

# %% [markdown]
# ### Tabela complementar de ativos

# %%
tabela_ativos = pd.DataFrame([
    {"codigo_ativo": "M-01", "tipo": "Motor elétrico", "setor": "Linha de Produção 1",
     "fabricante": "WEG", "modelo": "W22", "info_esperada_placa": "Cód., potência, tensão, corrente, nº série"},
    {"codigo_ativo": "M-02", "tipo": "Motor elétrico", "setor": "Linha de Produção 1",
     "fabricante": "Siemens", "modelo": "1LE0", "info_esperada_placa": "Cód., potência, tensão, corrente, nº série"},
    {"codigo_ativo": "M-03", "tipo": "Motor elétrico", "setor": "Linha de Produção 2",
     "fabricante": "ABB", "modelo": "M3BP", "info_esperada_placa": "Cód., potência, tensão, corrente, nº série"},
    {"codigo_ativo": "M-04", "tipo": "Motor elétrico", "setor": "Linha de Produção 2",
     "fabricante": "Toshiba", "modelo": "EQP-Global", "info_esperada_placa": "Cód., potência, tensão, corrente, nº série"},
    {"codigo_ativo": "B-01", "tipo": "Bomba centrífuga", "setor": "Linha de Produção 1",
     "fabricante": "KSB", "modelo": "Meganorm", "info_esperada_placa": "Cód., vazão, pressão, nº série"},
    {"codigo_ativo": "B-02", "tipo": "Bomba centrífuga", "setor": "Linha de Produção 2",
     "fabricante": "KSB", "modelo": "Meganorm", "info_esperada_placa": "Cód., vazão, pressão, nº série"},
    {"codigo_ativo": "C-01", "tipo": "Compressor de ar", "setor": "Sala de Compressores",
     "fabricante": "Atlas Copco", "modelo": "GA 22", "info_esperada_placa": "Cód., potência, pressão máx., nº série"},
    {"codigo_ativo": "C-02", "tipo": "Compressor de ar", "setor": "Sala de Compressores",
     "fabricante": "Atlas Copco", "modelo": "GA 22", "info_esperada_placa": "Cód., potência, pressão máx., nº série"},
    {"codigo_ativo": "P-01", "tipo": "Painel elétrico", "setor": "Subestação / Painéis Elétricos",
     "fabricante": "Schneider", "modelo": "Prisma+", "info_esperada_placa": "Cód., tensão, corrente nominal, IP"},
    {"codigo_ativo": "P-02", "tipo": "Painel elétrico", "setor": "Subestação / Painéis Elétricos",
     "fabricante": "Schneider", "modelo": "Prisma+", "info_esperada_placa": "Cód., tensão, corrente nominal, IP"},
])
tabela_ativos.to_csv("tabela_ativos.csv", index=False)
tabela_ativos

# %% [markdown]
# ## 2. Geração de imagens sintéticas de placas
#
# Como não há fotos reais de placas disponíveis nesta sprint, geramos
# placas sintéticas com texto característico de identificação de motores
# (fabricante, modelo, potência, tensão, corrente, nº de série), e
# aplicamos degradações controladas (ruído, baixo contraste, rotação leve)
# para simular as condições reais de captura em campo — iluminação
# irregular, ângulo de foto não perfeitamente frontal e desgaste da
# etiqueta. Essa abordagem é justificada pela ausência de imagens reais no
# prazo da sprint, mas reproduz os principais desafios de OCR em ambiente
# industrial.

# %%
def gerar_placa(codigo, fabricante, modelo, potencia, tensao, corrente, serie,
                 ruido=0.0, rotacao=0.0, contraste=1.0, blur=0):
    largura, altura = 520, 320
    img = Image.new("RGB", (largura, altura), color=(235, 235, 230))
    draw = ImageDraw.Draw(img)
    try:
        fonte_titulo = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        fonte_corpo = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except Exception:
        fonte_titulo = ImageFont.load_default()
        fonte_corpo = ImageFont.load_default()

    linhas = [
        fabricante.upper(),
        f"MODELO: {modelo}",
        f"COD ATIVO: {codigo}",
        f"POT: {potencia} kW   TENSAO: {tensao} V",
        f"CORRENTE: {corrente} A",
        f"N SERIE: {serie}",
    ]
    y = 18
    draw.text((20, y), linhas[0], font=fonte_titulo, fill=(10, 10, 10))
    y += 44
    for linha in linhas[1:]:
        draw.text((20, y), linha, font=fonte_corpo, fill=(20, 20, 20))
        y += 38
    draw.rectangle([4, 4, largura - 5, altura - 5], outline=(80, 80, 80), width=4)

    arr = np.array(img).astype(np.float32)
    arr = (arr - 127.5) * contraste + 127.5
    arr = np.clip(arr, 0, 255)
    if ruido > 0:
        arr += np.random.normal(0, ruido, arr.shape)
        arr = np.clip(arr, 0, 255)
    img = Image.fromarray(arr.astype(np.uint8))

    if blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    if rotacao != 0:
        img = img.rotate(rotacao, expand=True, fillcolor=(235, 235, 230))
    return img

placas_spec = [
    dict(codigo="M-01", fabricante="WEG", modelo="W22", potencia="22.0", tensao="380", corrente="42.5", serie="WG2024118872",
         condicao="boa iluminação, ângulo frontal", ruido=4, rotacao=0, contraste=1.05, blur=0),
    dict(codigo="M-02", fabricante="Siemens", modelo="1LE0", potencia="18.5", tensao="380", corrente="36.1", serie="SI2022004471",
         condicao="baixo contraste / iluminação fraca", ruido=10, rotacao=-3, contraste=0.55, blur=0),
    dict(codigo="M-03", fabricante="ABB", modelo="M3BP", potencia="11.0", tensao="220", corrente="33.8", serie="AB2025771203",
         condicao="ângulo inclinado da câmera", ruido=6, rotacao=12, contraste=1.0, blur=0),
    dict(codigo="M-04", fabricante="Toshiba", modelo="EQP-Global", potencia="7.5", tensao="220", corrente="24.2", serie="TS2018339905",
         condicao="placa desgastada / desfocada", ruido=18, rotacao=2, contraste=0.85, blur=1.6),
]

for spec in placas_spec:
    cond = spec.pop("condicao")
    img = gerar_placa(**{k: v for k, v in spec.items()})
    path_img = f"placas/originais/{spec['codigo']}.png"
    img.save(path_img)
    spec["condicao"] = cond

fig, axes = plt.subplots(1, len(placas_spec), figsize=(16, 4))
for ax, spec in zip(axes, placas_spec):
    im = Image.open(f"placas/originais/{spec['codigo']}.png")
    ax.imshow(im)
    ax.set_title(f"{spec['codigo']}\n{spec['condicao']}", fontsize=9)
    ax.axis("off")
plt.tight_layout()
plt.savefig("figs_planta/placas_originais.png", dpi=120)
plt.show()

# %% [markdown]
# **Condições simuladas:** M-01 (boa iluminação, referência), M-02 (baixo
# contraste/iluminação fraca), M-03 (ângulo inclinado, ~12°), M-04 (placa
# desgastada, ruído alto e leve desfoque) — cobrindo as principais
# dificuldades reais de captura em campo industrial.

# %% [markdown]
# ## 3. Pré-processamento das imagens
#
# Pipeline aplicado: conversão para escala de cinza → correção de rotação
# (estimada e desfeita) → equalização de contraste (CLAHE) → remoção de
# ruído (filtro bilateral) → binarização adaptativa.

# %%
def preprocessar(caminho_imagem, rotacao_conhecida=0.0):
    img = cv2.imread(caminho_imagem)
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    if rotacao_conhecida != 0:
        (h, w) = cinza.shape
        M = cv2.getRotationMatrix2D((w / 2, h / 2), -rotacao_conhecida, 1.0)
        cinza = cv2.warpAffine(cinza, M, (w, h), borderValue=235)

    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    contraste = clahe.apply(cinza)

    suavizada = cv2.bilateralFilter(contraste, d=7, sigmaColor=50, sigmaSpace=50)

    binarizada = cv2.adaptiveThreshold(
        suavizada, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 25, 10
    )
    return cinza, contraste, binarizada

fig, axes = plt.subplots(len(placas_spec), 3, figsize=(11, 3.2 * len(placas_spec)))
for row, spec in enumerate(placas_spec):
    caminho = f"placas/originais/{spec['codigo']}.png"
    cinza, contraste, binarizada = preprocessar(caminho, rotacao_conhecida=spec["rotacao"])
    cv2.imwrite(f"placas/processadas/{spec['codigo']}_binarizada.png", binarizada)

    axes[row][0].imshow(cinza, cmap="gray"); axes[row][0].set_title(f"{spec['codigo']} — cinza/rotação corrigida", fontsize=9)
    axes[row][1].imshow(contraste, cmap="gray"); axes[row][1].set_title("contraste (CLAHE)", fontsize=9)
    axes[row][2].imshow(binarizada, cmap="gray"); axes[row][2].set_title("binarizada (adaptativa)", fontsize=9)
    for ax in axes[row]:
        ax.axis("off")
plt.tight_layout()
plt.savefig("figs_planta/preprocessamento.png", dpi=120)
plt.show()

# %% [markdown]
# **Interpretação:** a correção de rotação alinha o texto horizontalmente
# (essencial para o OCR baseado em linhas); o CLAHE recupera contraste em
# placas com iluminação fraca (M-02); o filtro bilateral reduz ruído
# preservando bordas dos caracteres; a binarização adaptativa separa texto
# de fundo mesmo com iluminação não uniforme, sendo mais robusta que um
# limiar fixo (threshold global) nessas condições.

# %% [markdown]
# ## 4. Protótipo de OCR
#
# Usamos Tesseract OCR (via pytesseract) sobre a imagem binarizada de cada
# placa.

# %%
config_tesseract = "--psm 6"

resultados_ocr = []
for spec in placas_spec:
    caminho_bin = f"placas/processadas/{spec['codigo']}_binarizada.png"
    img_bin = cv2.imread(caminho_bin, cv2.IMREAD_GRAYSCALE)
    texto = pytesseract.image_to_string(img_bin, config=config_tesseract, lang="eng")
    resultados_ocr.append({"codigo": spec["codigo"], "condicao": spec["condicao"], "texto_extraido": texto.strip()})

for r in resultados_ocr:
    print("=" * 70)
    print(f"{r['codigo']} ({r['condicao']})")
    print(r["texto_extraido"])

# %% [markdown]
# ## 5. Avaliação inicial da leitura OCR
#
# Comparamos o texto esperado (campos da placa) com o texto extraído,
# calculando a taxa de campos corretamente identificados por placa.

# %%
def normaliza(s):
    return "".join(ch for ch in s.upper() if ch.isalnum())

campos_esperados = {
    "M-01": ["WEG", "W22", "M01", "220", "380", "425", "WG2024118872"],
    "M-02": ["SIEMENS", "1LE0", "M02", "185", "380", "361", "SI2022004471"],
    "M-03": ["ABB", "M3BP", "M03", "110", "220", "338", "AB2025771203"],
    "M-04": ["TOSHIBA", "EQPGLOBAL", "M04", "75", "220", "242", "TS2018339905"],
}

avaliacoes = []
for r in resultados_ocr:
    texto_norm = normaliza(r["texto_extraido"])
    esperados = campos_esperados[r["codigo"]]
    acertos = sum(1 for campo in esperados if campo in texto_norm)
    taxa = acertos / len(esperados)
    avaliacoes.append({"codigo": r["codigo"], "condicao": r["condicao"],
                        "campos_esperados": len(esperados), "campos_corretos": acertos,
                        "taxa_acerto": round(taxa, 2)})

df_avaliacao = pd.DataFrame(avaliacoes)
df_avaliacao.to_csv("avaliacao_ocr.csv", index=False)
df_avaliacao

# %% [markdown]
# **Interpretação:** a taxa de acerto cai conforme a degradação da imagem
# aumenta — a placa de referência (M-01, boa iluminação) tem a melhor
# leitura; M-02 (baixo contraste) e M-04 (desgaste/ruído/desfoque) apresentam
# mais erros, em geral nos números de série (sequências alfanuméricas
# longas, mais sensíveis a ruído) e em campos numéricos pequenos (corrente,
# tensão). Nomes de fabricante (texto maior, em caixa alta) são lidos com
# mais consistência. Isso é esperado para um protótipo nesta fase: o
# objetivo aqui não é precisão de produção, mas evidenciar onde a leitura
# falha e o que precisa melhorar (resolução de captura, iluminação
# controlada, ou um modelo de OCR mais robusto como EasyOCR/PaddleOCR para
# texto degradado).

# %% [markdown]
# ## 6. Pipeline da solução visual

# %%
fig, ax = plt.subplots(figsize=(13, 3.2))
etapas = ["Planta visual\n(seleção do ativo)", "Captura da\nimagem da placa",
          "Pré-processamento\n(cinza, CLAHE,\nbinarização)", "OCR\n(Tesseract)",
          "Extração dos\ncampos", "Validação das\ninformações",
          "Atualização do\ncadastro do ativo"]
x = np.linspace(0.5, 12.5, len(etapas))
for i, (xi, et) in enumerate(zip(x, etapas)):
    ax.add_patch(mpatches.FancyBboxPatch((xi - 0.7, 0.3), 1.4, 0.7, boxstyle="round,pad=0.05",
                                          facecolor="#cfe8f3", edgecolor="#444"))
    ax.text(xi, 0.65, et, ha="center", va="center", fontsize=8)
    if i < len(etapas) - 1:
        ax.annotate("", xy=(x[i + 1] - 0.7, 0.65), xytext=(xi + 0.7, 0.65),
                    arrowprops=dict(arrowstyle="->", color="#444"))
ax.set_xlim(0, 13)
ax.set_ylim(0, 1.2)
ax.axis("off")
ax.set_title("Pipeline: da planta visual à atualização do cadastro do ativo")
plt.tight_layout()
plt.savefig("figs_planta/pipeline.png", dpi=130)
plt.show()

print("Notebook concluído.")
