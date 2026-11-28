"""Fábrica da aplicação Flask."""
import os

from flask import Flask

from . import db


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "chave-apenas-para-desenvolvimento"),
        DATABASE=os.environ.get(
            "DATABASE_PATH", os.path.join(app.instance_path, "estoque.db")
        ),
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    pasta_banco = os.path.dirname(os.path.abspath(app.config["DATABASE"]))
    os.makedirs(pasta_banco, exist_ok=True)

    db.init_app(app)
    with app.app_context():
        db.init_schema(db.get_db())

    @app.template_filter("brl")
    def formatar_brl(valor):
        texto = f"{float(valor):,.2f}"
        return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")

    from .routes import bp

    app.register_blueprint(bp)
    return app
