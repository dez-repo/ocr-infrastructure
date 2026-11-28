"""
Sprint 3 - Pilar 2: Automação do ciclo de eventos.
Executa: leitura -> regras -> alerta -> banco -> atualização do status.
"""
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from automacao.banco import (
    inicializar_banco, atualizar_status, registrar_evento,
    consultar_ativos, consultar_eventos
)
from automacao.regras import avaliar_sensores

LIMITES = BASE / "scraping" / "dados_motor.json"
SENSORES = BASE / "dados" / "sensores.json"

def carregar_json(caminho):
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except FileNotFoundError:
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")
    except json.JSONDecodeError as erro:
        raise ValueError(f"JSON inválido em {caminho}: {erro}")

def executar():
    try:
        inicializar_banco()

        contexto = carregar_json(LIMITES)
        sensores = carregar_json(SENSORES)
        limites = contexto["parametros_motor"]

        status, eventos = avaliar_sensores(sensores, limites)
        atualizar_status(sensores["ativo_id"], status, sensores["timestamp"])

        for evento in eventos:
            registrar_evento(evento)

        print("=" * 60)
        print("DIGITAL TWIN - AUTOMAÇÃO DE OCORRÊNCIAS")
        print("=" * 60)
        print(f"Ativo: {sensores['ativo_id']}")
        print(f"Status final: {status}")
        print(f"Eventos registrados: {len(eventos)}")

        for evento in eventos:
            print(f"\n[{evento['nivel']}] {evento['mensagem']}")
            print(f"Parâmetro: {evento['parametro']} = {evento['valor']}")
            print(f"Ação: {evento['acao_sugerida']}")

        print("\nAtivos no banco:")
        for linha in consultar_ativos():
            print(linha)

        print("\nHistórico de eventos:")
        for linha in consultar_eventos():
            print(linha)

    except Exception as erro:
        print(f"Falha na automação: {erro}")
        raise

if __name__ == "__main__":
    executar()
