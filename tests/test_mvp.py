import pytest
from app import create_app
from app.aplicacao.auth_service import autenticar_usuario
from app.aplicacao.registro_service import (
    buscar_registro_por_id,
    consultar_registros,
    criar_registro,
    editar_registro,
)


@pytest.fixture
def db_path(tmp_path):
    arquivo_db = str(tmp_path / "teste_mvp.db")
    create_app({"TESTING": True, "DATABASE": arquivo_db})
    return arquivo_db


@pytest.fixture
def client(tmp_path):
    arquivo_db = str(tmp_path / "teste_web.db")
    app = create_app({"TESTING": True, "DATABASE": arquivo_db})
    with app.test_client() as c:
        yield c


def test_autenticacao_scrypt(db_path):
    ok, _, user = autenticar_usuario(db_path, "admin", "Loger@2026")
    assert ok is True
    assert user["username"] == "admin"

    falha, _, _ = autenticar_usuario(db_path, "admin", "senha_errada")
    assert falha is False


def test_criar_e_editar_preservando_id_e_data_criacao(db_path):
    ok, erros, novo_id = criar_registro(db_path, "Registro Piloto", "Detalhes iniciais", 1)
    assert ok is True
    assert erros == []

    criado = buscar_registro_por_id(db_path, novo_id)
    assert criado["status"] == "Pendente"

    ok_edit, erros_edit = editar_registro(
        db_path, novo_id, "Registro Piloto Atualizado", "Nova desc", 2, "Em andamento"
    )
    assert ok_edit is True
    assert erros_edit == []

    atualizado = buscar_registro_por_id(db_path, novo_id)
    assert atualizado["id_registro"] == criado["id_registro"]
    assert atualizado["data_criacao"] == criado["data_criacao"]
    assert atualizado["status"] == "Em andamento"


def test_consulta_filtros_e_paginacao(db_path):
    for i in range(22):
        criar_registro(db_path, f"Lote Teste {i}", None, 1)

    pag1 = consultar_registros(db_path, busca_titulo="Lote Teste", pagina=1)
    assert pag1["total"] == 22
    assert len(pag1["itens"]) == 20
    assert pag1["total_paginas"] == 2


def test_integracao_fluxo_login_cadastro_e_csrf(client):
    resp_protegida = client.get("/registros", follow_redirects=False)
    assert resp_protegida.status_code == 302

    login_page = client.get("/login")
    html = login_page.data.decode("utf-8")
    token = html.split('name="_csrf_token" value="')[1].split('"')[0]

    resp_login = client.post(
        "/login",
        data={"_csrf_token": token, "username": "admin", "senha": "Loger@2026"},
        follow_redirects=True,
    )
    assert b"Vis" in resp_login.data

    resp_sem_csrf = client.post("/registros/novo", data={"titulo": "Sem token", "id_categoria": "1"})
    assert resp_sem_csrf.status_code == 400
