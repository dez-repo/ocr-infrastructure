"""Sprint 4 (RAG) - interface HTTP do assistente (FastAPI).

  GET  /                 saude do servico e se o indice e os modelos estao presentes
  POST /perguntar        {"pergunta": "..."} -> resposta, filtros, fontes (requer ANTHROPIC_API_KEY)
  POST /contexto         {"pergunta": "..."} -> so filtros e contexto recuperado, sem chamar o LLM
  GET  /buscar?q=...&motor_id=2&inicio=...&fim=...   -> trechos da base documental

Rodar: uvicorn api_assistente:app --port 8001   (dentro de sprint4_rag/)
Documentacao interativa: http://localhost:8001/docs
"""
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from assistente import extrair_filtros, montar_contexto, perguntar
from config import INDICE, MODELO_ANOMALIAS, MODELO_FALHAS
from recuperacao import buscar

app = FastAPI(title="FORZY - Assistente de manutencao (RAG)", version="1.0.0")


class Pergunta(BaseModel):
    pergunta: str


@app.get("/")
def saude():
    return {"status": "ok", "indice": INDICE.exists(), "modelo_falhas": MODELO_FALHAS.exists(),
            "modelo_anomalias": MODELO_ANOMALIAS.exists(), "llm_configurado": bool(os.environ.get("ANTHROPIC_API_KEY"))}


@app.post("/perguntar")
def api_perguntar(p: Pergunta):
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise HTTPException(503, "ANTHROPIC_API_KEY nao configurada; use POST /contexto para ver o que seria enviado ao LLM")
    r = perguntar(p.pergunta, modo="api")
    return {k: r[k] for k in ("resposta", "filtros", "fontes_no_contexto", "fontes_citadas", "trechos_recuperados")}


@app.post("/contexto")
def api_contexto(p: Pergunta):
    f = extrair_filtros(p.pergunta)
    blocos, fontes, _ = montar_contexto(p.pergunta, f)
    return {"filtros": f, "fontes": fontes, "contexto": blocos}


@app.get("/buscar")
def api_buscar(q: str, motor_id: int | None = None, inicio: str | None = None, fim: str | None = None, k: int = 4):
    return buscar(q, motor_id, inicio, fim, k)
