"""Camada de apresentação: rotas HTTP e renderização das telas."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from . import services
from .db import get_db
from .services import ErroDeNegocio

bp = Blueprint("main", __name__)


@bp.route("/")
def painel():
    conn = get_db()
    return render_template(
        "painel.html",
        resumo=services.resumo(conn),
        alertas=services.produtos_estoque_baixo(conn),
    )


# ------------------------------------------------------------------- produtos
@bp.route("/produtos")
def produtos():
    conn = get_db()
    busca = request.args.get("busca", "")
    categoria_id = request.args.get("categoria_id", "")
    try:
        lista = services.listar_produtos(conn, busca, categoria_id or None)
    except ValueError:
        lista = []
        flash("Filtro de categoria inválido.", "erro")
    return render_template(
        "produtos.html",
        produtos=lista,
        categorias=services.listar_categorias(conn),
        busca=busca,
        categoria_id=categoria_id,
    )


@bp.route("/produtos/novo", methods=["GET", "POST"])
def produto_novo():
    conn = get_db()
    categorias = services.listar_categorias(conn)
    if request.method == "POST":
        try:
            services.criar_produto(conn, request.form)
            flash("Produto cadastrado com sucesso.", "sucesso")
            return redirect(url_for("main.produtos"))
        except ErroDeNegocio as erro:
            flash(str(erro), "erro")
            return render_template(
                "produto_form.html", produto=request.form, categorias=categorias, novo=True
            ), 400
    if not categorias:
        flash("Cadastre ao menos uma categoria antes de cadastrar produtos.", "erro")
        return redirect(url_for("main.categorias"))
    return render_template("produto_form.html", produto={}, categorias=categorias, novo=True)


@bp.route("/produtos/<int:produto_id>/editar", methods=["GET", "POST"])
def produto_editar(produto_id):
    conn = get_db()
    categorias = services.listar_categorias(conn)
    try:
        atual = services.obter_produto(conn, produto_id)
    except ErroDeNegocio as erro:
        flash(str(erro), "erro")
        return redirect(url_for("main.produtos"))
    if request.method == "POST":
        try:
            services.editar_produto(conn, produto_id, request.form)
            flash("Produto atualizado com sucesso.", "sucesso")
            return redirect(url_for("main.produtos"))
        except ErroDeNegocio as erro:
            flash(str(erro), "erro")
            return render_template(
                "produto_form.html", produto=request.form, categorias=categorias,
                novo=False, produto_id=produto_id, saldo=atual["quantidade"],
            ), 400
    return render_template(
        "produto_form.html", produto=dict(atual), categorias=categorias,
        novo=False, produto_id=produto_id, saldo=atual["quantidade"],
    )


@bp.route("/produtos/<int:produto_id>/excluir", methods=["POST"])
def produto_excluir(produto_id):
    try:
        services.excluir_produto(get_db(), produto_id)
        flash("Produto excluído com sucesso.", "sucesso")
    except ErroDeNegocio as erro:
        flash(str(erro), "erro")
    return redirect(url_for("main.produtos"))


# ----------------------------------------------------------------- categorias
@bp.route("/categorias", methods=["GET", "POST"])
def categorias():
    conn = get_db()
    status = 200
    if request.method == "POST":
        try:
            services.criar_categoria(conn, request.form.get("nome"))
            flash("Categoria cadastrada com sucesso.", "sucesso")
            return redirect(url_for("main.categorias"))
        except ErroDeNegocio as erro:
            flash(str(erro), "erro")
            status = 400
    return render_template("categorias.html", categorias=services.listar_categorias(conn)), status


# -------------------------------------------------------------- movimentações
@bp.route("/movimentar", methods=["GET", "POST"])
def movimentar():
    conn = get_db()
    lista = services.listar_produtos(conn)
    selecionado = request.values.get("produto_id", "")
    tipo = request.values.get("tipo", "ENTRADA")
    if request.method == "POST":
        try:
            saldo = services.registrar_movimentacao(
                conn,
                request.form.get("produto_id"),
                tipo,
                request.form.get("quantidade"),
                request.form.get("motivo"),
            )
            flash(f"Movimentação registrada. Novo saldo: {saldo} unidade(s).", "sucesso")
            return redirect(url_for("main.movimentar", produto_id=selecionado, tipo=tipo))
        except ErroDeNegocio as erro:
            flash(str(erro), "erro")
            return render_template(
                "movimentar.html", produtos=lista, selecionado=selecionado, tipo=tipo
            ), 400
    return render_template("movimentar.html", produtos=lista, selecionado=selecionado, tipo=tipo)


@bp.route("/movimentacoes")
def movimentacoes():
    conn = get_db()
    produto_id = request.args.get("produto_id", "")
    try:
        lista = services.listar_movimentacoes(conn, produto_id or None)
    except ValueError:
        lista = []
        flash("Filtro de produto inválido.", "erro")
    return render_template(
        "movimentacoes.html",
        movimentacoes=lista,
        produtos=services.listar_produtos(conn),
        produto_id=produto_id,
    )
