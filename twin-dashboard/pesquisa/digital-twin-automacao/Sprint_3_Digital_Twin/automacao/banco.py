"""Persistência SQLite do Digital Twin."""
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / "digital_twin.db"

def conectar():
    return sqlite3.connect(DB)

def inicializar_banco():
    with conectar() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS ativos (
            id TEXT PRIMARY KEY,
            nome TEXT NOT NULL,
            status TEXT NOT NULL,
            ultima_atualizacao TEXT NOT NULL
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ativo_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            nivel TEXT NOT NULL,
            parametro TEXT NOT NULL,
            valor REAL NOT NULL,
            limite REAL,
            mensagem TEXT NOT NULL,
            acao_sugerida TEXT NOT NULL
        )
        """)
        conn.execute("""
        INSERT OR IGNORE INTO ativos
        (id, nome, status, ultima_atualizacao)
        VALUES ('MOTOR-001', 'Motor de Indução Principal', 'NORMAL', datetime('now'))
        """)
        conn.commit()

def atualizar_status(ativo_id, status, timestamp):
    with conectar() as conn:
        conn.execute(
            "UPDATE ativos SET status=?, ultima_atualizacao=? WHERE id=?",
            (status, timestamp, ativo_id)
        )
        conn.commit()

def registrar_evento(evento):
    with conectar() as conn:
        conn.execute("""
        INSERT INTO eventos
        (ativo_id, timestamp, nivel, parametro, valor, limite, mensagem, acao_sugerida)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            evento["ativo_id"], evento["timestamp"], evento["nivel"],
            evento["parametro"], evento["valor"], evento["limite"],
            evento["mensagem"], evento["acao_sugerida"]
        ))
        conn.commit()

def consultar_ativos():
    with conectar() as conn:
        return conn.execute("SELECT * FROM ativos").fetchall()

def consultar_eventos():
    with conectar() as conn:
        return conn.execute("SELECT * FROM eventos ORDER BY id DESC").fetchall()
