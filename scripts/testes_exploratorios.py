"""Testes exploratórios (robustez e segurança) e medições de desempenho.

Uso: python scripts/testes_exploratorios.py          (imprime os resultados em JSON)
Cada teste usa um banco temporário; nada é gravado no banco real.
"""
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db, services  # noqa: E402


def exploratorios():
    pasta = tempfile.mkdtemp()
    app = create_app({"TESTING": True, "DATABASE": os.path.join(pasta, "e.db")})
    c = app.test_client()
    c.post("/categorias", data={"nome": "Geral"})
    base = {"categoria_id": "1", "preco": "1", "quantidade": "1", "estoque_minimo": "0"}
    c.post("/produtos/novo", data={**base, "codigo": "X1", "nome": "<script>alert(1)</script>"})
    c.post("/produtos/novo", data={**base, "codigo": "X2", "nome": "Oferta 50% off"})
    c.post("/produtos/novo", data={**base, "codigo": "X3", "nome": "Borracha", "quantidade": "5"})
    r = []

    def teste(tid, descricao, esperado, funcao):
        try:
            obtido, ok = funcao()
        except Exception as erro:  # exceção não tratada = falha do teste
            obtido, ok = f"exceção não tratada: {type(erro).__name__}", False
        r.append({"id": tid, "descricao": descricao, "esperado": esperado,
                  "obtido": obtido, "ok": bool(ok)})

    def xss():
        h = c.get("/produtos").get_data(as_text=True)
        return "HTML escapado", "<script>alert(1)</script>" not in h and "&lt;script&gt;" in h

    def sqli():
        resp = c.get("/produtos", query_string={"busca": "' OR 1=1 --"})
        h = resp.get_data(as_text=True)
        return f"HTTP {resp.status_code}; nenhum produto listado", (
            resp.status_code == 200 and "X1" not in h and "Borracha" not in h)

    def curinga():
        h = c.get("/produtos", query_string={"busca": "%"}).get_data(as_text=True)
        return "somente o produto com '%' no nome", ("Oferta" in h and "Borracha" not in h)

    def gigante():
        resp = c.post("/movimentar", data={"produto_id": "1", "tipo": "ENTRADA",
                                           "quantidade": str(10 ** 30)})
        return f"HTTP {resp.status_code}", resp.status_code == 400

    def infinito():
        resp = c.post("/produtos/novo", data={**base, "codigo": "Z", "nome": "Z", "preco": "1e999"})
        return f"HTTP {resp.status_code}", resp.status_code == 400

    def inexistente():
        resp = c.get("/produtos/9999/editar")
        return f"HTTP {resp.status_code} (redireciona com mensagem)", resp.status_code == 302

    def filtro():
        resp = c.get("/produtos", query_string={"categoria_id": "abc"})
        return f"HTTP {resp.status_code} com mensagem de erro", (
            resp.status_code == 200 and "Filtro de categoria inválido" in resp.get_data(as_text=True))

    def sem_produto():
        resp = c.post("/movimentar", data={"produto_id": "", "tipo": "ENTRADA", "quantidade": "1"})
        return f"HTTP {resp.status_code}", resp.status_code == 400

    def tipo_invalido():
        resp = c.post("/movimentar", data={"produto_id": "1", "tipo": "XYZ", "quantidade": "1"})
        return f"HTTP {resp.status_code}", resp.status_code == 400

    def rota():
        resp = c.get("/rota-inexistente")
        return f"HTTP {resp.status_code}", resp.status_code == 404

    def limite():
        resp = c.post("/movimentar", data={"produto_id": "3", "tipo": "SAIDA", "quantidade": "5"})
        conn = db.conectar(app.config["DATABASE"])
        saldo = services.obter_produto(conn, 3)["quantidade"]
        conn.close()
        return f"HTTP {resp.status_code}; saldo final {saldo}", resp.status_code == 302 and saldo == 0

    teste("TE01", "Script HTML no nome do produto (XSS)", "Texto exibido escapado", xss)
    teste("TE02", "Injeção de SQL no campo de busca", "Nenhum dado vazado; HTTP 200", sqli)
    teste("TE03", "Busca por “%” (curinga do LIKE)", "Tratado como texto literal", curinga)
    teste("TE04", "Quantidade de entrada gigante (10^30)", "Recusada com HTTP 400", gigante)
    teste("TE05", "Preço infinito (1e999)", "Recusado com HTTP 400", infinito)
    teste("TE06", "Editar produto inexistente", "Redirecionamento com mensagem", inexistente)
    teste("TE07", "Filtro de categoria não numérico", "Mensagem de erro, sem falha", filtro)
    teste("TE08", "Movimentar sem selecionar produto", "Recusado com HTTP 400", sem_produto)
    teste("TE09", "Tipo de movimentação inválido", "Recusado com HTTP 400", tipo_invalido)
    teste("TE10", "Rota inexistente", "HTTP 404", rota)
    teste("TE11", "Saída igual ao saldo (valor-limite)", "Permitida; saldo final 0", limite)
    return r


def desempenho(n=1000):
    pasta = tempfile.mkdtemp()
    caminho = os.path.join(pasta, "p.db")
    conn = db.conectar(caminho)
    db.init_schema(conn)
    cat = services.criar_categoria(conn, "Geral")
    t = time.perf_counter()
    for i in range(n):
        services.criar_produto(conn, {"codigo": f"C{i}", "nome": f"Produto {i}", "categoria_id": cat,
                                      "preco": "1", "quantidade": i % 50, "estoque_minimo": 10})
    cadastro = time.perf_counter() - t
    t = time.perf_counter()
    services.listar_produtos(conn)
    listar = time.perf_counter() - t
    t = time.perf_counter()
    services.listar_produtos(conn, "Produto 99")
    buscar = time.perf_counter() - t
    t = time.perf_counter()
    for i in range(1, n + 1):
        services.registrar_movimentacao(conn, i, "ENTRADA", 1, "teste")
    movs = time.perf_counter() - t
    t = time.perf_counter()
    services.resumo(conn)
    resumo = time.perf_counter() - t
    conn.close()
    app = create_app({"TESTING": True, "DATABASE": caminho})
    c = app.test_client()
    reqs = 100
    t = time.perf_counter()
    for _ in range(reqs):
        c.get("/produtos")
    http_lista = (time.perf_counter() - t) / reqs
    t = time.perf_counter()
    for _ in range(reqs):
        c.get("/")
    http_painel = (time.perf_counter() - t) / reqs
    return {"produtos": n,
            "cadastro_ms_por_produto": cadastro * 1000 / n,
            "listar_ms": listar * 1000, "buscar_ms": buscar * 1000,
            "movimentacao_ms_por_operacao": movs * 1000 / n, "resumo_ms": resumo * 1000,
            "http_lista_ms": http_lista * 1000, "http_painel_ms": http_painel * 1000,
            "requisicoes": reqs}


if __name__ == "__main__":
    print(json.dumps({"exploratorios": exploratorios(), "desempenho": desempenho()},
                     ensure_ascii=False, indent=2))
