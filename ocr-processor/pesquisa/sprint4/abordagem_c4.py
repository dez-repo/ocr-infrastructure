"""Sprint 4 - Abordagem C4: LLM multimodal com prompt revisto, segunda visao
pre-processada da placa e validacao de dominio na saida.

Mudancas em relacao a C da Sprint 3 (../sprint3/abordagem_c.py, intocada):

1. Duas visoes da mesma placa: a foto original e uma versao com a geometria
   corrigida e o texto realcado (black-hat + CLAHE; deconvolucao de Wiener
   quando a foto esta sem nitidez). Gerada por realce.py, a mesma etapa de
   pre-processamento da B4.
2. Prompt com as regras do cadastro (sigla do fabricante + ano na serie,
   letra do codigo = tipo do ativo) e uma lista "duvidas": o modelo declara
   em quais campos ha algum caractere que ele nao distingue com certeza. Os
   tres erros de C na Sprint 3 foram exatamente leituras plausiveis de
   caracteres degradados (8/0, H/M, 9/0).
3. Pos-processamento: campo listado em "duvidas" vira vazio, e o registro
   passa pela mesma validacao de dominio da B4 (validacao.py).

Modos, como na Sprint 3 (mesmo prompt e mesmo parser nos dois):
  --modo api     chama a API (ANTHROPIC_API_KEY), envia as duas imagens
  --modo sessao  consome resultados/<conjunto>/leituras_<ID>_raw.json, escrito
                 por leitores multimodais que receberam so o prompt e as
                 imagens, com nomes anonimizados (sem o codigo no nome do
                 arquivo) e sem acesso a gabarito, catalogo ou projeto.

--prompt s3 reproduz a C da Sprint 3 (prompt original, so a foto original,
sem validacao) com o leitor atual: serve para separar o ganho do prompt do
ganho de troca de modelo.

--duvidas revisar (saida C4r) usa as MESMAS leituras da C4, mas mantem os
campos em duvida e os marca para revisao humana em vez de anula-los. Esse
modo foi definido depois da execucao no teste (ver relatorio, secao 5).
"""
import argparse
import base64
import json
import os
import re
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "sprint3"))
sys.path.insert(0, BASE)
from abordagem_c import PROMPT as PROMPT_S3, parse_resposta  # noqa: E402
from validacao import validar, CAMPOS  # noqa: E402
from executar import CONJUNTOS  # noqa: E402

PROMPT_S4 = """Voce e um sistema de leitura de placas de identificacao de ativos
industriais. Voce recebe DUAS imagens da MESMA placa:
  1. a foto original, como saiu da camera;
  2. a mesma placa com a geometria corrigida e o texto realcado por
     processamento de imagem (pode ter artefatos, mas costuma mostrar texto
     que o reflexo, as manchas ou o desfoque apagaram na original).
Use as duas para ler. A placa pode ser de motor eletrico, bomba centrifuga,
compressor de ar ou painel eletrico e pode estar degradada.

Responda SOMENTE com um objeto JSON, sem texto em volta e sem bloco de codigo:

{
  "codigo":     "codigo do ativo, formato LETRA-NN (ex.: M-01, B-03)",
  "fabricante": "nome do fabricante em CAIXA ALTA, sem espacos",
  "modelo":     "modelo, alfanumerico em caixa alta, sem espacos",
  "serie":      "numero de serie: 2 letras seguidas de 10 digitos",
  "campo_1":    "1o valor numerico da placa, so o numero, sem unidade",
  "campo_2":    "2o valor numerico da placa, so o numero, sem unidade",
  "campo_3":    "3o valor numerico da placa, so o numero, sem unidade",
  "duvidas":    ["campos em que algum caractere nao esta nitido"]
}

Os tres campos numericos seguem a ordem da placa:
  motor eletrico    -> potencia (kW), tensao (V), corrente (A)
  bomba centrifuga  -> vazao (m3/h), pressao (bar), rotacao (rpm)
  compressor de ar  -> potencia (kW), pressao maxima (bar), vazao (l/s)
  painel eletrico   -> tensao (V), corrente nominal (A), grau IP (ex.: IP54)
Copie os numeros com as casas decimais como estao impressas (22.0, nao 22).

Regras do cadastro, para conferir o que voce leu (nao para preencher):
- a letra do codigo indica o tipo: M motor, B bomba, C compressor, P painel;
- o numero de serie comeca com a sigla de 2 letras do fabricante, seguida
  do ano de fabricacao (4 digitos) e de mais 6 digitos.

Regras de leitura:
- Transcreva so o que voce consegue LER. Nao invente, nao complete.
- Se um campo estiver ilegivel ou coberto, devolva "".
- Se voce leu o campo mas ha QUALQUER caractere nele que voce nao distingue
  com certeza (por exemplo 0/8, 0/9, H/M, 1/7, 5/6, O/0), devolva o valor
  que voce leu E coloque o nome do campo em "duvidas". Prefira declarar a
  duvida a entregar um valor errado."""

MODELO_API = "claude-sonnet-4-5"


def interpretar(texto, prompt, duvidas_modo="anular"):
    """Mesmo parser de C (Sprint 3) + duvidas + validacao (so no prompt s4).

    duvidas_modo="anular":  campo em duvida vira vazio (modo conservador, o
                            que foi congelado antes de rodar o teste);
    duvidas_modo="revisar": campo em duvida mantem o valor e entra na lista
                            "revisar" para conferencia humana.
    Devolve (campos, motivos, revisar).
    """
    campos = parse_resposta(texto)
    if prompt == "s3":
        return campos, [], []
    m = re.search(r"\{.*\}", texto or "", re.S)
    duvidas = []
    if m:
        try:
            duvidas = json.loads(m.group(0)).get("duvidas") or []
        except json.JSONDecodeError:
            pass
    motivos, revisar = [], []
    for c in duvidas:
        if c in campos and campos[c]:
            if duvidas_modo == "revisar":
                revisar.append(c)
            else:
                motivos.append(f"{c}={campos[c]!r}: declarado em duvida pelo modelo")
                campos[c] = ""
    campos, mv = validar(campos)
    revisar = [c for c in revisar if campos[c]]
    return campos, motivos + mv, revisar


def rodar_api(conjunto, prompt):
    import anthropic
    cli = anthropic.Anthropic()
    dir_img = os.path.join(CONJUNTOS[conjunto], "imagens")
    dir_realce = os.path.join(BASE, "resultados", conjunto, "realce")
    bruto = {}
    for nome in sorted(os.listdir(dir_img)):
        t0 = time.time()
        conteudo = []
        caminhos = [os.path.join(dir_img, nome)]
        if prompt == "s4":
            caminhos.append(os.path.join(dir_realce, nome))
        for c in caminhos:
            with open(c, "rb") as f:
                conteudo.append({"type": "image", "source": {
                    "type": "base64", "media_type": "image/png",
                    "data": base64.standard_b64encode(f.read()).decode()}})
        conteudo.append({"type": "text", "text": PROMPT_S4 if prompt == "s4" else PROMPT_S3})
        msg = cli.messages.create(model=MODELO_API, max_tokens=500,
                                  messages=[{"role": "user", "content": conteudo}])
        bruto[nome] = {"resposta": msg.content[0].text, "tempo_s": round(time.time() - t0, 3),
                       "tokens_entrada": msg.usage.input_tokens,
                       "tokens_saida": msg.usage.output_tokens}
        print(f"[C4/{prompt}] {nome}", flush=True)
    return bruto


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=["api", "sessao"], default="sessao")
    ap.add_argument("--conjunto", choices=CONJUNTOS, default="teste")
    ap.add_argument("--prompt", choices=["s4", "s3"], default="s4")
    ap.add_argument("--duvidas", choices=["anular", "revisar"], default="anular")
    a = ap.parse_args()
    aid = "C3n" if a.prompt == "s3" else ("C4r" if a.duvidas == "revisar" else "C4")
    id_raw = "C3n" if a.prompt == "s3" else "C4"
    dir_res = os.path.join(BASE, "resultados", a.conjunto)
    caminho_raw = os.path.join(dir_res, f"leituras_{id_raw}_raw.json")
    if a.modo == "api":
        bruto = rodar_api(a.conjunto, a.prompt)
        with open(caminho_raw, "w", encoding="utf-8") as f:
            json.dump(bruto, f, ensure_ascii=False, indent=2)
    with open(caminho_raw, encoding="utf-8") as f:
        bruto = json.load(f)
    saida = {}
    for nome, reg in sorted(bruto.items()):
        texto = reg["resposta"] if isinstance(reg["resposta"], str) else json.dumps(reg["resposta"])
        campos, motivos, revisar = interpretar(texto, a.prompt, a.duvidas)
        saida[nome] = {"campos": campos, "texto_bruto": texto,
                       "tempo_s": reg.get("tempo_s", float("nan")), "rejeitados": motivos,
                       "revisar": revisar}
    with open(os.path.join(dir_res, f"leituras_{aid}.json"), "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=2)
    print(f"-> resultados/{a.conjunto}/leituras_{aid}.json ({len(saida)} imagens, modo {a.modo})")


if __name__ == "__main__":
    main()
