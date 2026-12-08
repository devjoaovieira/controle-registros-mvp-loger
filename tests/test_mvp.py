import re
import pytest
from app import create_app
from app.aplicacao.auth_service import autenticar_usuario, usuario_bloqueado
from app.aplicacao.registro_service import (
    buscar_registro_por_id,
    consultar_registros,
    criar_registro,
    editar_registro,
    listar_categorias_ativas,
    validar_dados_registro,
)


@pytest.fixture
def db_path(tmp_path):
    arquivo_db = str(tmp_path / "teste_unitario.db")
    create_app({"TESTING": True, "DATABASE": arquivo_db})
    return arquivo_db


@pytest.fixture
def client(tmp_path):
    arquivo_db = str(tmp_path / "teste_integracao.db")
    app = create_app({"TESTING": True, "DATABASE": arquivo_db})
    with app.test_client() as c:
        yield c


def _extrair_csrf(html: str) -> str:
    match = re.search(r'name="_csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


# --- TESTES UNITÁRIOS ---

def test_unitario_autenticacao_scrypt_e_bloqueio(db_path):
    ok, _, user = autenticar_usuario(db_path, "admin", "Loger@2026")
    assert ok is True
    assert user["username"] == "admin"

    vazio, _, _ = autenticar_usuario(db_path, "", "")
    assert vazio is False

    for _ in range(5):
        falha, _, _ = autenticar_usuario(db_path, "usuario_teste_bloqueio", "errada")
        assert falha is False

    assert usuario_bloqueado("usuario_teste_bloqueio") is True
    bloqueado, msg, _ = autenticar_usuario(db_path, "usuario_teste_bloqueio", "errada")
    assert bloqueado is False
    assert "Aguarde" in msg


def test_unitario_validacao_e_criacao_registro(db_path):
    categorias = listar_categorias_ativas(db_path)
    assert len(categorias) == 3

    erros_vazios, _ = validar_dados_registro(db_path, "", None, "abc")
    assert "O título é obrigatório." in erros_vazios
    assert "Selecione uma categoria válida." in erros_vazios

    erros_longo, _ = validar_dados_registro(db_path, "A" * 151, None, 1)
    assert "O título deve ter no máximo 150 caracteres." in erros_longo

    ok, erros, novo_id = criar_registro(
        db_path,
        "Conferir documentos do processo piloto",
        "Verificar se os campos do controle demonstrativo estão preenchidos",
        1,
    )
    assert ok is True
    assert erros == []

    criado = buscar_registro_por_id(db_path, novo_id)
    assert criado["status"] == "Pendente"
    assert criado["categoria_nome"] == "Documentação"


def test_unitario_edicao_preserva_id_e_data_criacao(db_path):
    _, _, novo_id = criar_registro(db_path, "Registro Original", "Desc 1", 1)
    antes = buscar_registro_por_id(db_path, novo_id)

    ok_edit, erros = editar_registro(
        db_path, novo_id, "Registro Editado", "Desc 2", 2, "Em andamento"
    )
    assert ok_edit is True
    assert erros == []

    depois = buscar_registro_por_id(db_path, novo_id)
    assert depois["id_registro"] == antes["id_registro"]
    assert depois["data_criacao"] == antes["data_criacao"]
    assert depois["status"] == "Em andamento"

    inexistente, erros_inex = editar_registro(db_path, 99999, "X", None, 1, "Pendente")
    assert inexistente is False
    assert "Registro não encontrado." in erros_inex


def test_unitario_consulta_filtros_e_paginacao(db_path):
    for i in range(22):
        criar_registro(db_path, f"Item Lote {i}", None, 1)

    pag1 = consultar_registros(db_path, busca_titulo="Item Lote", id_categoria="1", status="Pendente", pagina=1)
    assert pag1["total"] == 22
    assert len(pag1["itens"]) == 20
    assert pag1["total_paginas"] == 2

    pag2 = consultar_registros(db_path, busca_titulo="Item Lote", pagina=99)
    assert pag2["pagina"] == 2
    assert len(pag2["itens"]) == 2


# --- TESTES DE INTEGRAÇÃO ---

def test_integracao_protecao_rotas_e_csrf(client):
    resp = client.get("/registros", follow_redirects=False)
    assert resp.status_code == 302

    resp_csrf = client.post("/registros/novo", data={"titulo": "Sem CSRF", "id_categoria": "1"})
    assert resp_csrf.status_code == 400


def test_integracao_fluxo_completo_login_crud_e_logout(client):
    login_html = client.get("/login").data.decode("utf-8")
    token = _extrair_csrf(login_html)

    resp_login = client.post(
        "/login",
        data={"_csrf_token": token, "username": "admin", "senha": "Loger@2026"},
        follow_redirects=True,
    )
    assert resp_login.status_code == 200
    assert "Visão inicial" in resp_login.data.decode("utf-8")

    novo_html = client.get("/registros/novo").data.decode("utf-8")
    token = _extrair_csrf(novo_html)
    resp_criar = client.post(
        "/registros/novo",
        data={
            "_csrf_token": token,
            "titulo": "Registro Integracao 01",
            "descricao": "Teste ponta a ponta",
            "id_categoria": "1",
        },
        follow_redirects=True,
    )
    lista_html = resp_criar.data.decode("utf-8")
    assert "Registro Integracao 01" in lista_html

    resp_filtro = client.get("/registros?titulo=Inexistente999&pagina=abc")
    assert "Nenhum registro encontrado" in resp_filtro.data.decode("utf-8")

    editar_html = client.get("/registros/4/editar").data.decode("utf-8")
    token = _extrair_csrf(editar_html)
    resp_editar = client.post(
        "/registros/4/editar",
        data={
            "_csrf_token": token,
            "titulo": "Registro Integracao 01 Atualizado",
            "descricao": "Atualizado",
            "id_categoria": "2",
            "status": "Concluído",
        },
        follow_redirects=True,
    )
    assert "Registro Integracao 01 Atualizado" in resp_editar.data.decode("utf-8")

    resp_404 = client.get("/rota-inexistente")
    assert resp_404.status_code == 404

    logout_token = _extrair_csrf(client.get("/").data.decode("utf-8"))
    resp_logout = client.post("/logout", data={"_csrf_token": logout_token}, follow_redirects=True)
    assert "Sessão encerrada com segurança." in resp_logout.data.decode("utf-8")
