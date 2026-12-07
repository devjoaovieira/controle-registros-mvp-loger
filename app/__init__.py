import os
import secrets
from flask import Flask, session, request, abort, render_template
from app.persistencia.database import init_db


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder="apresentacao/templates",
        static_folder="apresentacao/static",
    )

    default_db = os.path.join(app.root_path, "..", "instance", "mvp_loger.db")
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-key-mvp-loger-2026"),
        DATABASE=os.path.abspath(default_db),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("HTTPS_ENABLED", "0") == "1",
    )

    if test_config:
        app.config.update(test_config)

    init_db(app.config["DATABASE"])

    @app.before_request
    def verificar_csrf():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_hex(32)
        if request.method == "POST":
            token_sessao = session.get("_csrf_token")
            token_form = request.form.get("_csrf_token")
            if not token_sessao or token_sessao != token_form:
                abort(400, description="Token CSRF inválido ou ausente.")

    @app.context_processor
    def injetar_csrf():
        return {"csrf_token": session.get("_csrf_token", "")}

    @app.errorhandler(404)
    def pagina_nao_encontrada(_err):
        return render_template("erro.html", codigo=404, mensagem="Recurso não encontrado."), 404

    @app.errorhandler(400)
    def requisicao_invalida(err):
        return render_template("erro.html", codigo=400, mensagem=str(err.description)), 400

    from app.apresentacao.routes import bp
    app.register_blueprint(bp)

    return app
