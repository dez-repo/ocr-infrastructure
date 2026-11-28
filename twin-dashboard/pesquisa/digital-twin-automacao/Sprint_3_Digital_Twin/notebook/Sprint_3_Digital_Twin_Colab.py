# Sprint 3 — Digital Twin
# Execução no Google Colab

!pip -q install requests beautifulsoup4

# 1. Importar os módulos
import sys
from pathlib import Path

BASE = Path.cwd()
sys.path.append(str(BASE))

# 2. Executar o scraping
!python scraping/scraper.py

# 3. Visualizar dados externos coletados
import json
with open("scraping/dados_motor.json", encoding="utf-8") as f:
    dados = json.load(f)
dados

# 4. Executar automação de ocorrências
!python automacao/automacao_eventos.py

# 5. Consultar banco
import sqlite3
conn = sqlite3.connect("digital_twin.db")
print("ATIVOS")
for row in conn.execute("SELECT * FROM ativos"):
    print(row)

print("\nEVENTOS")
for row in conn.execute("SELECT * FROM eventos"):
    print(row)
conn.close()
