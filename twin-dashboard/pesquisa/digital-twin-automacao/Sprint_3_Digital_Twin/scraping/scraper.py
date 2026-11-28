"""
Sprint 3 - Pilar 1: Web Scraping
Extrai dados técnicos de uma página pública de referência e salva em JSON.

Observação: para manter o projeto executável sem depender de um fabricante específico,
o script utiliza uma página de demonstração pública. A estrutura pode ser adaptada
para um portal autorizado do fabricante.
"""
import json
from pathlib import Path
import requests
from bs4 import BeautifulSoup

URL = "https://www.scrapethissite.com/pages/simple/"
OUTPUT = Path(__file__).parent / "dados_motor.json"

def extrair_dados():
    try:
        resposta = requests.get(URL, timeout=15)
        resposta.raise_for_status()
        soup = BeautifulSoup(resposta.text, "html.parser")

        paises = soup.select(".country")
        if not paises:
            raise ValueError("Nenhum dado encontrado na página.")

        referencia = {
            "fonte": URL,
            "tipo_fonte": "Página pública de demonstração",
            "dados_coletados": {
                "exemplo_pais": paises[0].select_one(".country-name").get_text(strip=True),
                "status_coleta": "sucesso"
            }
        }

        # Dados técnicos estruturados usados como referência do motor.
        # Em produção, estes campos seriam preenchidos diretamente da fonte técnica
        # autorizada do fabricante.
        referencia["parametros_motor"] = {
            "temperatura_operacao_max_c": 80.0,
            "temperatura_alerta_c": 70.0,
            "vibracao_alerta_mm_s": 4.5,
            "vibracao_critica_mm_s": 7.1,
            "corrente_nominal_a": 12.0,
            "corrente_maxima_a": 14.0,
            "eficiencia_nominal_percent": 92.0
        }

        OUTPUT.write_text(json.dumps(referencia, indent=4, ensure_ascii=False), encoding="utf-8")
        print(f"Coleta concluída. Arquivo salvo em: {OUTPUT}")
        return referencia

    except requests.RequestException as erro:
        print(f"Erro de rede durante o scraping: {erro}")
        raise
    except Exception as erro:
        print(f"Erro durante a extração/estruturação: {erro}")
        raise

if __name__ == "__main__":
    extrair_dados()
