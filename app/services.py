"""Camada de serviços: regras de negócio e validações (RN01 a RN07).

Todas as funções recebem uma conexão SQLite, o que permite testá-las
sem depender do Flask.
"""
import math
import sqlite3


class ErroDeNegocio(Exception):
    """Violação de regra de negócio ou entrada inválida (mensagem exibível ao usuário)."""


# ---------------------------------------------------------------- utilitários
def _texto(valor, campo, maximo, obrigatorio=True):
    texto = (valor or "").strip()
    if obrigatorio and not texto:
        raise ErroDeNegocio(f"{campo} é obrigatório.")
    if len(texto) > maximo:
        raise ErroDeNegocio(f"{campo} deve ter no máximo {maximo} caracteres.")
    return texto


LIMITE_MAXIMO = 1_000_000_000


def _inteiro(valor, campo, minimo=0):
    try:
        numero = int(str(valor).strip())
    except (TypeError, ValueError):
        raise ErroDeNegocio(f"{campo} deve ser um número inteiro.") from None
    if numero < minimo:
        raise ErroDeNegocio(f"{campo} deve ser maior ou igual a {minimo}.")
    if numero > LIMITE_MAXIMO:
        raise ErroDeNegocio(f"{campo} deve ser menor ou igual a {LIMITE_MAXIMO}.")
    return numero


def _preco(valor):
    try:
        numero = float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        raise ErroDeNegocio("Preço deve ser um número válido.") from None
    if math.isnan(numero) or math.isinf(numero) or numero < 0:
        raise ErroDeNegocio("Preço deve ser maior ou igual a zero.")  # RN03
    if numero > LIMITE_MAXIMO:
        raise ErroDeNegocio(f"Preço deve ser menor ou igual a {LIMITE_MAXIMO}.")
    return round(numero, 2)


# ----------------------------------------------------------------- categorias
def criar_categoria(conn, nome):
    nome = _texto(nome, "Nome da categoria", 60)
    existe = conn.execute("SELECT 1 FROM categoria WHERE nome = ?", (nome,)).fetchone()
    if existe:  # RN06
        raise ErroDeNegocio(f"A categoria '{nome}' já existe.")
    with conn:
        cur = conn.execute("INSERT INTO categoria (nome) VALUES (?)", (nome,))
    return cur.lastrowid


def listar_categorias(conn):
    return conn.execute("SELECT id, nome FROM categoria ORDER BY nome").fetchall()


# ------------------------------------------------------------------- produtos
def obter_produto(conn, produto_id):
    produto = conn.execute(
        "SELECT p.*, c.nome AS categoria FROM produto p "
        "JOIN categoria c ON c.id = p.categoria_id WHERE p.id = ?",
        (produto_id,),
    ).fetchone()
    if produto is None:
        raise ErroDeNegocio("Produto não encontrado.")
    return produto


def _validar_produto(conn, dados, ignorar_id=None):
    codigo = _texto(dados.get("codigo"), "Código", 30)
    nome = _texto(dados.get("nome"), "Nome", 100)
    categoria_id = _inteiro(dados.get("categoria_id"), "Categoria", minimo=1)
    if conn.execute("SELECT 1 FROM categoria WHERE id = ?", (categoria_id,)).fetchone() is None:
        raise ErroDeNegocio("Categoria inexistente.")
    preco = _preco(dados.get("preco"))
    estoque_minimo = _inteiro(dados.get("estoque_minimo") or 0, "Estoque mínimo")  # RN03
    duplicado = conn.execute(
        "SELECT id FROM produto WHERE codigo = ?", (codigo,)
    ).fetchone()
    if duplicado and duplicado["id"] != ignorar_id:  # RN01
        raise ErroDeNegocio(f"Já existe um produto com o código '{codigo}'.")
    return {
        "codigo": codigo,
        "nome": nome,
        "categoria_id": categoria_id,
        "preco": preco,
        "estoque_minimo": estoque_minimo,
    }


def criar_produto(conn, dados):
    campos = _validar_produto(conn, dados)
    quantidade = _inteiro(dados.get("quantidade") or 0, "Quantidade inicial")  # RN03
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO produto "
                "(codigo, nome, categoria_id, preco, quantidade, estoque_minimo) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (campos["codigo"], campos["nome"], campos["categoria_id"],
                 campos["preco"], quantidade, campos["estoque_minimo"]),
            )
            if quantidade > 0:
                conn.execute(
                    "INSERT INTO movimentacao (produto_id, tipo, quantidade, motivo) "
                    "VALUES (?, 'ENTRADA', ?, 'Estoque inicial')",
                    (cur.lastrowid, quantidade),
                )
    except sqlite3.IntegrityError:
        raise ErroDeNegocio(f"Já existe um produto com o código '{campos['codigo']}'.") from None
    return cur.lastrowid


def editar_produto(conn, produto_id, dados):
    """Edita dados cadastrais. O saldo NÃO é editável aqui (RN07)."""
    obter_produto(conn, produto_id)
    campos = _validar_produto(conn, dados, ignorar_id=produto_id)
    try:
        with conn:
            conn.execute(
                "UPDATE produto SET codigo = ?, nome = ?, categoria_id = ?, preco = ?, "
                "estoque_minimo = ? WHERE id = ?",
                (campos["codigo"], campos["nome"], campos["categoria_id"],
                 campos["preco"], campos["estoque_minimo"], produto_id),
            )
    except sqlite3.IntegrityError:
        raise ErroDeNegocio(f"Já existe um produto com o código '{campos['codigo']}'.") from None


def excluir_produto(conn, produto_id):
    produto = obter_produto(conn, produto_id)
    if produto["quantidade"] > 0:  # RN04
        raise ErroDeNegocio(
            f"Não é possível excluir '{produto['nome']}': ainda há "
            f"{produto['quantidade']} unidade(s) em estoque."
        )
    with conn:
        conn.execute("DELETE FROM movimentacao WHERE produto_id = ?", (produto_id,))
        conn.execute("DELETE FROM produto WHERE id = ?", (produto_id,))


def listar_produtos(conn, busca="", categoria_id=None):
    sql = (
        "SELECT p.*, c.nome AS categoria FROM produto p "
        "JOIN categoria c ON c.id = p.categoria_id WHERE 1 = 1"
    )
    params = []
    busca = (busca or "").strip()
    if busca:
        # escapa os curingas do LIKE para que "%" e "_" sejam buscados literalmente
        termo = busca.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        sql += " AND (p.nome LIKE ? ESCAPE '\\' OR p.codigo LIKE ? ESCAPE '\\')"
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria_id:
        sql += " AND p.categoria_id = ?"
        params.append(int(categoria_id))
    sql += " ORDER BY p.nome"
    return conn.execute(sql, params).fetchall()


# --------------------------------------------------------------- movimentações
def registrar_movimentacao(conn, produto_id, tipo, quantidade, motivo=""):
    """Registra entrada ou saída e atualiza o saldo de forma atômica (RN02, RN07)."""
    tipo = (tipo or "").strip().upper()
    if tipo not in ("ENTRADA", "SAIDA"):
        raise ErroDeNegocio("Tipo de movimentação inválido.")
    quantidade = _inteiro(quantidade, "Quantidade", minimo=1)  # RN03
    motivo = _texto(motivo, "Motivo", 200, obrigatorio=False)
    produto = obter_produto(conn, produto_id)

    with conn:
        if tipo == "ENTRADA":
            conn.execute(
                "UPDATE produto SET quantidade = quantidade + ? WHERE id = ?",
                (quantidade, produto_id),
            )
        else:
            cur = conn.execute(
                "UPDATE produto SET quantidade = quantidade - ? "
                "WHERE id = ? AND quantidade >= ?",
                (quantidade, produto_id, quantidade),
            )
            if cur.rowcount == 0:  # RN02
                raise ErroDeNegocio(
                    f"Saldo insuficiente: '{produto['nome']}' possui apenas "
                    f"{produto['quantidade']} unidade(s)."
                )
        conn.execute(
            "INSERT INTO movimentacao (produto_id, tipo, quantidade, motivo) VALUES (?, ?, ?, ?)",
            (produto_id, tipo, quantidade, motivo),
        )
    return obter_produto(conn, produto_id)["quantidade"]


def listar_movimentacoes(conn, produto_id=None, limite=200):
    sql = (
        "SELECT m.*, p.nome AS produto, p.codigo FROM movimentacao m "
        "JOIN produto p ON p.id = m.produto_id"
    )
    params = []
    if produto_id:
        sql += " WHERE m.produto_id = ?"
        params.append(int(produto_id))
    sql += " ORDER BY m.id DESC LIMIT ?"
    params.append(limite)
    return conn.execute(sql, params).fetchall()


# --------------------------------------------------------------------- painel
def produtos_estoque_baixo(conn):
    """RN05: produto com quantidade menor ou igual ao estoque mínimo."""
    return conn.execute(
        "SELECT p.*, c.nome AS categoria FROM produto p "
        "JOIN categoria c ON c.id = p.categoria_id "
        "WHERE p.quantidade <= p.estoque_minimo ORDER BY p.quantidade, p.nome"
    ).fetchall()


def resumo(conn):
    linha = conn.execute(
        "SELECT COUNT(*) AS produtos, COALESCE(SUM(quantidade), 0) AS unidades, "
        "COALESCE(SUM(quantidade * preco), 0) AS valor_total FROM produto"
    ).fetchone()
    return {
        "produtos": linha["produtos"],
        "unidades": linha["unidades"],
        "valor_total": linha["valor_total"],
        "em_alerta": len(produtos_estoque_baixo(conn)),
    }
