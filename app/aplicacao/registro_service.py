from datetime import datetime, timezone
from app.persistencia.database import get_connection

STATUS_PERMITIDOS = ("Pendente", "Em andamento", "Concluído")
TAMANHO_PAGINA = 20


def listar_categorias_ativas(db_path: str) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id_categoria, nome, descricao FROM categoria WHERE ativo = 1 ORDER BY id_categoria"
        ).fetchall()
    return [dict(r) for r in rows]


def validar_dados_registro(
    db_path: str,
    titulo: str,
    descricao: str | None,
    id_categoria_raw: str | int | None,
    status: str | None = "Pendente",
    modo_edicao: bool = False,
) -> tuple[list[str], dict]:
    erros: list[str] = []
    titulo_limpo = (titulo or "").strip()
    desc_limpa = (descricao or "").strip() or None

    if not titulo_limpo:
        erros.append("O título é obrigatório.")
    elif len(titulo_limpo) > 150:
        erros.append("O título deve ter no máximo 150 caracteres.")

    try:
        id_categoria = int(id_categoria_raw) if id_categoria_raw not in (None, "") else 0
    except (ValueError, TypeError):
        id_categoria = 0

    with get_connection(db_path) as conn:
        cat = conn.execute(
            "SELECT id_categoria FROM categoria WHERE id_categoria = ? AND ativo = 1",
            (id_categoria,),
        ).fetchone()
    if not cat:
        erros.append("Selecione uma categoria válida.")

    status_final = (status or "Pendente").strip() if modo_edicao else "Pendente"
    if status_final not in STATUS_PERMITIDOS:
        erros.append("Status inválido. Escolha Pendente, Em andamento ou Concluído.")

    return erros, {
        "titulo": titulo_limpo,
        "descricao": desc_limpa,
        "id_categoria": id_categoria,
        "status": status_final,
    }


def criar_registro(
    db_path: str, titulo: str, descricao: str | None, id_categoria_raw: str | int | None
) -> tuple[bool, list[str], int | None]:
    erros, dados = validar_dados_registro(
        db_path, titulo, descricao, id_categoria_raw, status="Pendente", modo_edicao=False
    )
    if erros:
        return False, erros, None

    agora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO registro (titulo, descricao, status, data_criacao, data_atualizacao, id_categoria)
            VALUES (?, ?, 'Pendente', ?, ?, ?)
            """,
            (dados["titulo"], dados["descricao"], agora, agora, dados["id_categoria"]),
        )
        conn.commit()
        return True, [], cur.lastrowid


def buscar_registro_por_id(db_path: str, id_registro: int) -> dict | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT r.id_registro, r.titulo, r.descricao, r.status,
                   r.data_criacao, r.data_atualizacao, r.id_categoria,
                   c.nome AS categoria_nome
            FROM registro r
            JOIN categoria c ON c.id_categoria = r.id_categoria
            WHERE r.id_registro = ?
            """,
            (id_registro,),
        ).fetchone()
    return dict(row) if row else None


def editar_registro(
    db_path: str,
    id_registro: int,
    titulo: str,
    descricao: str | None,
    id_categoria_raw: str | int | None,
    status: str | None,
) -> tuple[bool, list[str]]:
    existente = buscar_registro_por_id(db_path, id_registro)
    if not existente:
        return False, ["Registro não encontrado."]

    erros, dados = validar_dados_registro(
        db_path, titulo, descricao, id_categoria_raw, status=status, modo_edicao=True
    )
    if erros:
        return False, erros

    agora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE registro
            SET titulo = ?, descricao = ?, status = ?, data_atualizacao = ?, id_categoria = ?
            WHERE id_registro = ?
            """,
            (
                dados["titulo"],
                dados["descricao"],
                dados["status"],
                agora,
                dados["id_categoria"],
                id_registro,
            ),
        )
        conn.commit()
    return True, []


def consultar_registros(
    db_path: str,
    busca_titulo: str = "",
    id_categoria: str = "",
    status: str = "",
    pagina: int = 1,
) -> dict:
    pagina_atual = max(1, pagina)
    filtros = ["1=1"]
    params: list = []

    if busca_titulo.strip():
        filtros.append("r.titulo LIKE ?")
        params.append(f"%{busca_titulo.strip()}%")

    if id_categoria.strip().isdigit():
        filtros.append("r.id_categoria = ?")
        params.append(int(id_categoria.strip()))

    if status.strip() in STATUS_PERMITIDOS:
        filtros.append("r.status = ?")
        params.append(status.strip())

    where_sql = " AND ".join(filtros)

    with get_connection(db_path) as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM registro r WHERE {where_sql}", params
        ).fetchone()[0]

        total_paginas = max(1, (total + TAMANHO_PAGINA - 1) // TAMANHO_PAGINA)
        if pagina_atual > total_paginas:
            pagina_atual = total_paginas

        offset = (pagina_atual - 1) * TAMANHO_PAGINA
        rows = conn.execute(
            f"""
            SELECT r.id_registro, r.titulo, r.descricao, r.status,
                   r.data_criacao, r.data_atualizacao, r.id_categoria,
                   c.nome AS categoria_nome
            FROM registro r
            JOIN categoria c ON c.id_categoria = r.id_categoria
            WHERE {where_sql}
            ORDER BY r.id_registro DESC
            LIMIT ? OFFSET ?
            """,
            [*params, TAMANHO_PAGINA, offset],
        ).fetchall()

    return {
        "itens": [dict(r) for r in rows],
        "total": total,
        "pagina": pagina_atual,
        "total_paginas": total_paginas,
        "tamanho_pagina": TAMANHO_PAGINA,
    }
