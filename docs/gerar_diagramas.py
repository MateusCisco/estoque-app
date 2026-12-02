"""Gera os diagramas (UML de casos de uso, ER e arquitetura) usados na documentação."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, FancyBboxPatch, FancyArrowPatch

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagramas")
os.makedirs(PASTA, exist_ok=True)


def ator(ax, x, y, nome):
    ax.add_patch(plt.Circle((x, y + 0.9), 0.22, fill=False, lw=1.5))
    ax.plot([x, x], [y + 0.68, y + 0.1], "k", lw=1.5)
    ax.plot([x - 0.35, x + 0.35], [y + 0.5, y + 0.5], "k", lw=1.5)
    ax.plot([x, x - 0.3], [y + 0.1, y - 0.4], "k", lw=1.5)
    ax.plot([x, x + 0.3], [y + 0.1, y - 0.4], "k", lw=1.5)
    ax.text(x, y - 0.75, nome, ha="center", va="top", fontsize=10, fontweight="bold")


def casos_de_uso():
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.set_xlim(0, 10); ax.set_ylim(0, 7.2); ax.axis("off")
    ax.add_patch(Rectangle((2.3, 0.3), 5.4, 6.8, fill=False, lw=1.5))
    ax.text(5, 6.8, "Sistema de Controle de Estoque", ha="center", fontsize=11, fontweight="bold")
    casos = {
        "UC01": (5, 5.9, "UC01 - Gerenciar produtos\n(RF01, RF02, RF03, RF04)"),
        "UC02": (5, 4.9, "UC02 - Gerenciar categorias\n(RF05)"),
        "UC03": (5, 3.9, "UC03 - Registrar entrada\n(RF06)"),
        "UC04": (5, 2.9, "UC04 - Registrar saída\n(RF07)"),
        "UC05": (5, 1.9, "UC05 - Consultar histórico\n(RF08)"),
        "UC06": (5, 0.9, "UC06 - Visualizar painel\ne alertas (RF09)"),
    }
    for chave, (x, y, texto) in casos.items():
        largura = 4.4
        ax.add_patch(Ellipse((x, y), largura, 0.8, fill=True, fc="#eaf1f8", ec="k", lw=1.2))
        ax.text(x, y, texto, ha="center", va="center", fontsize=8.5)
    ator(ax, 1.1, 3.4, "Operador\nde Estoque")
    ator(ax, 8.9, 1.2, "Gestor")
    for chave in ("UC01", "UC02", "UC03", "UC04", "UC05", "UC06"):
        x, y, _ = casos[chave]
        ax.plot([1.45, x - 2.2], [3.9, y], color="#444", lw=0.9)
    for chave in ("UC05", "UC06"):
        x, y, _ = casos[chave]
        ax.plot([8.55, x + 2.2], [1.7, y], color="#444", lw=0.9)
    fig.savefig(os.path.join(PASTA, "casos_de_uso.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def entidade(ax, x, y, titulo, atributos, largura=3.2):
    altura = 0.45 + 0.34 * len(atributos)
    ax.add_patch(Rectangle((x, y - altura), largura, altura, fc="white", ec="k", lw=1.4))
    ax.add_patch(Rectangle((x, y - 0.45), largura, 0.45, fc="#1f4e79", ec="k", lw=1.4))
    ax.text(x + largura / 2, y - 0.225, titulo, color="white", ha="center", va="center", fontsize=10, fontweight="bold")
    for i, texto in enumerate(atributos):
        ax.text(x + 0.1, y - 0.45 - 0.34 * (i + 0.55), texto, fontsize=8.3, va="center", family="DejaVu Sans Mono")
    return (x, y - altura, x + largura, y)


def modelo_er():
    fig, ax = plt.subplots(figsize=(11.4, 3.9))
    ax.set_xlim(0, 11.4); ax.set_ylim(2.5, 5.6); ax.axis("off")
    cat = entidade(ax, 0.2, 5.2, "CATEGORIA", ["PK id : INTEGER", "   nome : TEXT (único)"], 3.0)
    prod = entidade(ax, 4.1, 5.5, "PRODUTO", [
        "PK id : INTEGER", "   codigo : TEXT (único)", "   nome : TEXT", "FK categoria_id : INTEGER",
        "   preco : REAL (>= 0)", "   quantidade : INTEGER (>= 0)", "   estoque_minimo : INTEGER (>= 0)"], 3.4)
    mov = entidade(ax, 8.1, 5.2, "MOVIMENTACAO", [
        "PK id : INTEGER", "FK produto_id : INTEGER", "   tipo : ENTRADA | SAIDA", "   quantidade : INTEGER (> 0)",
        "   motivo : TEXT", "   data_hora : TEXT"], 3.2)
    ax.plot([cat[2], prod[0]], [4.6, 4.6], "k", lw=1.5)
    ax.text(cat[2] + 0.05, 4.7, "1", fontsize=10, fontweight="bold")
    ax.text(prod[0] - 0.25, 4.7, "N", fontsize=10, fontweight="bold")
    ax.text((cat[2] + prod[0]) / 2, 4.25, "possui", ha="center", fontsize=8.5, style="italic")
    ax.plot([prod[2], mov[0]], [4.6, 4.6], "k", lw=1.5)
    ax.text(prod[2] + 0.05, 4.7, "1", fontsize=10, fontweight="bold")
    ax.text(mov[0] - 0.25, 4.7, "N", fontsize=10, fontweight="bold")
    ax.text((prod[2] + mov[0]) / 2, 4.25, "registra", ha="center", fontsize=8.5, style="italic")
    fig.savefig(os.path.join(PASTA, "modelo_er.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def arquitetura():
    fig, ax = plt.subplots(figsize=(8, 6.2))
    ax.set_xlim(0, 8); ax.set_ylim(0, 6.2); ax.axis("off")
    blocos = [
        (5.2, "Navegador (HTML + CSS)\nInterface do usuário", "#f3e5d0"),
        (4.0, "routes.py + templates/\nCamada de apresentação (Flask)", "#dbe9f6"),
        (2.8, "services.py\nRegras de negócio e validações", "#d8efd9"),
        (1.6, "db.py + schema.sql\nAcesso a dados", "#efe0f3"),
        (0.4, "SQLite (estoque.db)\nPersistência", "#e6e6e6"),
    ]
    for y, texto, cor in blocos:
        ax.add_patch(FancyBboxPatch((1.2, y), 5.6, 0.85, boxstyle="round,pad=0.03", fc=cor, ec="k", lw=1.3))
        ax.text(4, y + 0.425, texto, ha="center", va="center", fontsize=10)
    for y in (5.2, 4.0, 2.8, 1.6):
        ax.add_patch(FancyArrowPatch((4, y), (4, y - 0.35), arrowstyle="<->", mutation_scale=14, lw=1.4))
    fig.savefig(os.path.join(PASTA, "arquitetura.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    casos_de_uso(); modelo_er(); arquitetura()
    print("Diagramas gerados em", PASTA)
