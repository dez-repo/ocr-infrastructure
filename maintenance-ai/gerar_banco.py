"""
gerar_banco.py
==============
Reconstrução documentada do script de geração da base `motor.db`.

Gera um banco SQLite com 20 motores industriais e 1.500 leituras de sensores
por motor (rotação, vibração, temperatura, corrente), intercalando operação
normal com janelas de falha (desbalanceamento, superaquecimento, falha
mecânica) precedidas por uma rampa de deterioração progressiva.

Uso:
    python gerar_banco.py
Gera/sobrescreve `motor.db` no diretório atual.
"""

import sqlite3
import random
from datetime import datetime, timedelta

import numpy as np

N_MOTORES = 20
N_LEITURAS_POR_MOTOR = 1500
SEED = 42

FABRICANTES_MODELOS = [
    ("Siemens", "1LE0"),
    ("ABB", "M3BP"),
    ("WEG", "W22"),
    ("Toshiba", "EQP-Global"),
]

TIPOS_FALHA = [
    (0, "Normal", "Operacao dentro dos parametros esperados."),
    (1, "Desbalanceamento", "Vibracao alta e rotacao instavel."),
    (2, "Superaquecimento", "Temperatura e corrente elevadas."),
    (3, "Falha mecanica", "Queda de rotacao com vibracao e corrente altas."),
]

# Parâmetros de operação normal (média, desvio)
NORMAL = dict(rotacao=(1800, 25), vibracao=(2.0, 0.4), temperatura=(70, 4), corrente=(13, 1))

# Padrões-alvo de cada tipo de falha (para onde a rampa converge)
PADRAO_FALHA = {
    1: dict(rotacao=(1650, 60), vibracao=(8.5, 1.2), temperatura=(72, 4), corrente=(13.5, 1.2)),
    2: dict(rotacao=(1790, 25), vibracao=(2.3, 0.5), temperatura=(95, 5), corrente=(17.5, 1.5)),
    3: dict(rotacao=(1400, 80), vibracao=(9.5, 1.5), temperatura=(80, 5), corrente=(18.0, 1.5)),
}


def gerar_serie_motor(rng, n=N_LEITURAS_POR_MOTOR):
    """Gera a série de leituras de um motor, com 0–2 janelas de falha e rampa."""
    rotacao = np.full(n, NORMAL["rotacao"][0], dtype=float)
    vibracao = np.full(n, NORMAL["vibracao"][0], dtype=float)
    temperatura = np.full(n, NORMAL["temperatura"][0], dtype=float)
    corrente = np.full(n, NORMAL["corrente"][0], dtype=float)
    falha = np.zeros(n, dtype=int)

    n_episodios = rng.choice([0, 1, 2], p=[0.15, 0.55, 0.30])
    cursor = int(n * 0.05)
    for _ in range(n_episodios):
        tipo = rng.choice([1, 2, 3])
        inicio = cursor + rng.integers(20, 120)
        duracao = rng.integers(150, 500)
        rampa = rng.integers(30, 100)
        fim = min(n - 1, inicio + duracao)
        if inicio >= n - 10:
            break
        alvo = PADRAO_FALHA[tipo]
        for i in range(inicio, fim):
            t = min(1.0, (i - inicio) / rampa)  # 0 -> 1 ao longo da rampa
            for serie, chave in [
                (rotacao, "rotacao"), (vibracao, "vibracao"),
                (temperatura, "temperatura"), (corrente, "corrente"),
            ]:
                base = NORMAL[chave][0]
                topo = alvo[chave][0]
                serie[i] = base + t * (topo - base)
            falha[inicio:fim] = tipo
        cursor = fim + rng.integers(50, 150)

    # ruído gaussiano em cima da série determinística
    rotacao += rng.normal(0, NORMAL["rotacao"][1], n)
    vibracao += rng.normal(0, NORMAL["vibracao"][1], n)
    temperatura += rng.normal(0, NORMAL["temperatura"][1], n)
    corrente += rng.normal(0, NORMAL["corrente"][1], n)

    return rotacao, vibracao, temperatura, corrente, falha


def main():
    rng = np.random.default_rng(SEED)
    random.seed(SEED)

    con = sqlite3.connect("motor.db")
    cur = con.cursor()

    cur.execute("DROP TABLE IF EXISTS motores")
    cur.execute("DROP TABLE IF EXISTS leituras")
    cur.execute("DROP TABLE IF EXISTS tipos_falha")

    cur.execute("""
        CREATE TABLE motores (
            motor_id        INTEGER PRIMARY KEY,
            fabricante      TEXT,
            modelo          TEXT,
            potencia_kw     REAL,
            ano_instalacao  INTEGER
        )
    """)
    cur.execute("""
        CREATE TABLE "leituras" (
            "motor_id" INTEGER,
            "timestamp" TIMESTAMP,
            "rotacao_rpm" REAL,
            "vibracao_mm_s" REAL,
            "temperatura_c" REAL,
            "corrente_a" REAL,
            "falha" INTEGER
        )
    """)
    cur.execute("""
        CREATE TABLE tipos_falha (
            codigo    INTEGER PRIMARY KEY,
            nome      TEXT,
            descricao TEXT
        )
    """)

    cur.executemany("INSERT INTO tipos_falha VALUES (?,?,?)", TIPOS_FALHA)

    inicio_tempo = datetime(2026, 1, 1)
    for motor_id in range(1, N_MOTORES + 1):
        fabricante, modelo = FABRICANTES_MODELOS[(motor_id - 1) % len(FABRICANTES_MODELOS)]
        potencia = float(rng.choice([7.5, 11.0, 18.5, 22.0, 30.0]))
        ano = int(rng.integers(2015, 2026))
        cur.execute(
            "INSERT INTO motores VALUES (?,?,?,?,?)",
            (motor_id, fabricante, modelo, potencia, ano),
        )

        rot, vib, temp, corr, falha = gerar_serie_motor(rng)
        rows = []
        for i in range(N_LEITURAS_POR_MOTOR):
            ts = inicio_tempo + timedelta(minutes=i)
            rows.append((
                motor_id, ts.strftime("%Y-%m-%d %H:%M:%S"),
                round(float(rot[i]), 2), round(float(vib[i]), 2),
                round(float(temp[i]), 2), round(float(corr[i]), 2),
                int(falha[i]),
            ))
        cur.executemany(
            "INSERT INTO leituras VALUES (?,?,?,?,?,?,?)", rows
        )

    con.commit()
    con.close()
    print(f"motor.db gerado com {N_MOTORES} motores x {N_LEITURAS_POR_MOTOR} leituras.")


if __name__ == "__main__":
    main()
