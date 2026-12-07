import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

        categorias_iniciais = [
            ("Documentação", "Conferência e controle de documentos operacionais e administrativos.", 1),
            ("Atendimento", "Solicitações internas e suporte entre áreas.", 1),
            ("Controle interno", "Rotinas de acompanhamento, inventário e auditoria.", 1),
        ]
        for nome, desc, ativo in categorias_iniciais:
            conn.execute(
                "INSERT OR IGNORE INTO categoria (nome, descricao, ativo) VALUES (?, ?, ?)",
                (nome, desc, ativo),
            )

        admin_exists = conn.execute(
            "SELECT 1 FROM usuario WHERE username = ?", ("admin",)
        ).fetchone()
        if not admin_exists:
            senha_hash = generate_password_hash("Loger@2026", method="scrypt")
            conn.execute(
                "INSERT INTO usuario (username, senha_hash) VALUES (?, ?)",
                ("admin", senha_hash),
            )

        total_reg = conn.execute("SELECT COUNT(*) FROM registro").fetchone()[0]
        if total_reg == 0:
            agora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            exemplos = [
                ("REG-001 — Revisar checklist de documentos", "Conferir documentos obrigatórios do fluxo piloto.", "Pendente", agora, agora, 1),
                ("REG-002 — Conferir solicitação interna", "Validar preenchimento da demanda administrativa.", "Em andamento", agora, agora, 2),
                ("REG-003 — Atualizar controle demonstrativo", "Consolidar status semanal da operação.", "Concluído", agora, agora, 3),
            ]
            conn.executemany(
                """
                INSERT INTO registro (titulo, descricao, status, data_criacao, data_atualizacao, id_categoria)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                exemplos,
            )
        conn.commit()
