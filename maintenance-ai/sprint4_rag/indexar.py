"""Sprint 4 (RAG) - prepara e indexa a base documental.

1. Le cada .md de documentacao/ e separa o cabecalho (metadados) do corpo.
2. Quebra o corpo em trechos, um por secao "## ": cada trecho carrega o titulo
   do documento e o titulo da secao, para fazer sentido sozinho no contexto.
3. Vetoriza com TF-IDF em duas visoes concatenadas: palavras (unigramas +
   bigramas) e n-gramas de caracteres (3 a 5, dentro da palavra). A visao de
   caracteres faz "superaquecendo" encontrar "superaquecimento", o que so
   palavras nao faz em portugues. Sem acento, caixa baixa, tf sublinear,
   vetor final normalizado. Salva vetorizador, matriz e metadados em indice/.

Por que TF-IDF e nao embeddings densos: a base e pequena (~100 documentos),
o vocabulario e tecnico e repetitivo (nomes de falha, grandezas, codigos de
motor) e o ambiente do projeto nao tem acesso garantido a um modelo de
embeddings. TF-IDF roda offline, e deterministico e foi suficiente na
avaliacao (avaliar_recuperacao.py). Trocar por embeddings esta nos proximos
passos.

Uso: python3 indexar.py
"""
import re

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.preprocessing import normalize

from config import DOCS, INDICE

# palavras vazias do portugues (sem acento, como o vetorizador ve o texto)
PARADAS = ("a o as os um uma de do da dos das em no na nos nas por para com sem que qual quais "
           "e ou se nao mais mas como foi ser esta estao esse essa isso este esta ele ela "
           "eu voce me meu minha seu sua ao aos pelo pela entre sobre ja tem ter ha "
           "posso pode devo deve fazer feito o que").split()


def ler_documento(caminho):
    txt = caminho.read_text(encoding="utf-8")
    _, cab, corpo = txt.split("---", 2)
    meta = {}
    for linha in cab.strip().splitlines():
        k, _, v = linha.partition(":")
        meta[k.strip()] = v.strip()
    meta["ativos"] = "todos" if meta.get("ativos") == "todos" else [int(x) for x in meta["ativos"].split(",")]
    return meta, corpo.strip()


def trechos(meta, corpo):
    partes = re.split(r"(?m)^## ", corpo)
    intro = partes[0].strip()
    for i, p in enumerate(partes[1:], 1):
        titulo_secao, _, conteudo = p.partition("\n")
        texto = f"{meta['titulo']} — {titulo_secao.strip()}\n{conteudo.strip()}"
        if i == 1 and intro:
            texto = f"{texto}\n{intro.splitlines()[-1] if intro else ''}"
        yield {"id": f"{meta['id']}#{i}", "doc_id": meta["id"], "secao": titulo_secao.strip(),
               "titulo": meta["titulo"], "tipo": meta["tipo"], "ativos": meta["ativos"],
               "data": meta.get("data"), "inicio": meta.get("inicio"), "fim": meta.get("fim"),
               "texto": texto}


def main():
    chunks = []
    for arq in sorted(DOCS.glob("*.md")):
        meta, corpo = ler_documento(arq)
        chunks.extend(trechos(meta, corpo))
    vet = FeatureUnion([
        ("palavras", TfidfVectorizer(strip_accents="unicode", lowercase=True, ngram_range=(1, 2),
                                     sublinear_tf=True, stop_words=PARADAS)),
        ("caracteres", TfidfVectorizer(strip_accents="unicode", lowercase=True, analyzer="char_wb",
                                       ngram_range=(3, 5), sublinear_tf=True)),
    ])
    matriz = normalize(vet.fit_transform([c["texto"] for c in chunks]))
    INDICE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"vetorizador": vet, "matriz": matriz, "trechos": chunks}, INDICE)
    n_docs = len({c["doc_id"] for c in chunks})
    print(f"{n_docs} documentos -> {len(chunks)} trechos, {matriz.shape[1]} dimensoes -> {INDICE.name}")


if __name__ == "__main__":
    main()
