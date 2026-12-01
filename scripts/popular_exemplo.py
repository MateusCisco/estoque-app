"""Popula o banco com dados de exemplo para demonstração.

Uso: python scripts/popular_exemplo.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import db, services  # noqa: E402

CAMINHO = os.environ.get("DATABASE_PATH", os.path.join("instance", "estoque.db"))
os.makedirs(os.path.dirname(os.path.abspath(CAMINHO)), exist_ok=True)

conn = db.conectar(CAMINHO)
db.init_schema(conn)

try:
    ids = {nome: services.criar_categoria(conn, nome)
           for nome in ("Papelaria", "Informática", "Limpeza")}
    exemplos = [
        ("PAP-001", "Caderno 200 folhas", "Papelaria", "18,90", 40, 10),
        ("PAP-002", "Caneta azul", "Papelaria", "2,50", 8, 20),
        ("INF-001", "Mouse sem fio", "Informática", "59,90", 15, 5),
        ("LIM-001", "Detergente 500 ml", "Limpeza", "3,40", 0, 12),
    ]
    for codigo, nome, categoria, preco, qtd, minimo in exemplos:
        services.criar_produto(conn, {
            "codigo": codigo, "nome": nome, "categoria_id": ids[categoria],
            "preco": preco, "quantidade": qtd, "estoque_minimo": minimo,
        })
    print("Dados de exemplo inseridos com sucesso.")
except services.ErroDeNegocio as erro:
    print(f"Nada foi inserido: {erro}")
finally:
    conn.close()
