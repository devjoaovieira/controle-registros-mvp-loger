from functools import wraps
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from app.aplicacao.auth_service import autenticar_usuario
from app.aplicacao.registro_service import (
    STATUS_PERMITIDOS,
    buscar_registro_por_id,
    consultar_registros,
    criar_registro,
    editar_registro,
    listar_categorias_ativas,
)

bp = Blueprint("main", __name__)


def login_obrigatorio(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "usuario" not in session:
            flash("Faça login para acessar o sistema.", "erro")
            return redirect(url_for("main.login"))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/login", methods=["GET", "POST"])
def login():
    if "usuario" in session:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        ok, msg, user_data = autenticar_usuario(
            current_app.config["DATABASE"],
            request.form.get("username", ""),
            request.form.get("senha", ""),
        )
        if ok and user_data:
            session.clear()
            session["usuario"] = user_data
            flash(msg, "sucesso")
            return redirect(url_for("main.index"))
        flash(msg, "erro")

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
@login_obrigatorio
def logout():
    session.clear()
    flash("Sessão encerrada com segurança.", "sucesso")
    return redirect(url_for("main.login"))


@bp.route("/")
@login_obrigatorio
def index():
    resumo = consultar_registros(current_app.config["DATABASE"], pagina=1)
    return render_template("index.html", total_registros=resumo["total"])


@bp.route("/registros")
@login_obrigatorio
def listar_registros():
    db = current_app.config["DATABASE"]
    titulo = request.args.get("titulo", "")
    id_categoria = request.args.get("categoria", "")
    status = request.args.get("status", "")
    try:
        pagina = int(request.args.get("pagina", "1"))
    except ValueError:
        pagina = 1

    resultado = consultar_registros(db, titulo, id_categoria, status, pagina)
    categorias = listar_categorias_ativas(db)
    return render_template(
        "registros_lista.html",
        resultado=resultado,
        categorias=categorias,
        status_permitidos=STATUS_PERMITIDOS,
        filtros={"titulo": titulo, "categoria": id_categoria, "status": status},
    )


@bp.route("/registros/novo", methods=["GET", "POST"])
@login_obrigatorio
def novo_registro():
    db = current_app.config["DATABASE"]
    categorias = listar_categorias_ativas(db)
    form_data = {"titulo": "", "descricao": "", "id_categoria": ""}

    if request.method == "POST":
        form_data = {
            "titulo": request.form.get("titulo", ""),
            "descricao": request.form.get("descricao", ""),
            "id_categoria": request.form.get("id_categoria", ""),
        }
        ok, erros, novo_id = criar_registro(
            db, form_data["titulo"], form_data["descricao"], form_data["id_categoria"]
        )
        if ok:
            flash(f"Registro #{novo_id} salvo com sucesso (Status inicial: Pendente).", "sucesso")
            return redirect(url_for("main.listar_registros"))
        for erro in erros:
            flash(erro, "erro")

    return render_template(
        "registro_form.html",
        modo="novo",
        categorias=categorias,
        status_permitidos=STATUS_PERMITIDOS,
        form_data=form_data,
    )


@bp.route("/registros/<int:id_registro>/editar", methods=["GET", "POST"])
@login_obrigatorio
def editar_registro_view(id_registro: int):
    db = current_app.config["DATABASE"]
    registro = buscar_registro_por_id(db, id_registro)
    if not registro:
        flash("Registro não encontrado.", "erro")
        return redirect(url_for("main.listar_registros"))

    categorias = listar_categorias_ativas(db)
    form_data = dict(registro)

    if request.method == "POST":
        form_data.update({
            "titulo": request.form.get("titulo", ""),
            "descricao": request.form.get("descricao", ""),
            "id_categoria": request.form.get("id_categoria", ""),
            "status": request.form.get("status", ""),
        })
        ok, erros = editar_registro(
            db,
            id_registro,
            form_data["titulo"],
            form_data["descricao"],
            form_data["id_categoria"],
            form_data["status"],
        )
        if ok:
            flash(f"Registro #{id_registro} atualizado com sucesso.", "sucesso")
            return redirect(url_for("main.listar_registros"))
        for erro in erros:
            flash(erro, "erro")

    return render_template(
        "registro_form.html",
        modo="editar",
        registro=registro,
        categorias=categorias,
        status_permitidos=STATUS_PERMITIDOS,
        form_data=form_data,
    )
