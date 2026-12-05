"""Testes automatizados das regras de negócio (camada de serviços).

Cada teste corresponde a um caso de teste (CT) do documento técnico.
Executar: python -m unittest -v
"""
import sqlite3
import unittest

from app import db, services
from app.services import ErroDeNegocio


class BaseTeste(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        db.init_schema(self.conn)
        self.cat = services.criar_categoria(self.conn, "Papelaria")

    def tearDown(self):
        self.conn.close()

    def novo_produto(self, codigo="P001", nome="Caderno", preco="10,50", qtd=10, minimo=2):
        return services.criar_produto(self.conn, {
            "codigo": codigo, "nome": nome, "categoria_id": self.cat,
            "preco": preco, "quantidade": qtd, "estoque_minimo": minimo,
        })


class TestProdutos(BaseTeste):
    def test_ct01_cadastrar_produto_valido(self):
        pid = self.novo_produto()
        produto = services.obter_produto(self.conn, pid)
        self.assertEqual(produto["nome"], "Caderno")
        self.assertEqual(produto["preco"], 10.50)
        self.assertEqual(produto["quantidade"], 10)
        # estoque inicial gera movimentação de entrada
        historico = services.listar_movimentacoes(self.conn, pid)
        self.assertEqual(len(historico), 1)
        self.assertEqual(historico[0]["tipo"], "ENTRADA")

    def test_ct02_codigo_duplicado_e_bloqueado(self):
        self.novo_produto(codigo="ABC")
        with self.assertRaises(ErroDeNegocio) as ctx:
            self.novo_produto(codigo="abc", nome="Outro")  # RN01 (sem diferenciar maiúsculas)
        self.assertIn("código", str(ctx.exception))

    def test_ct03_preco_negativo_e_campos_invalidos(self):
        with self.assertRaises(ErroDeNegocio):
            self.novo_produto(preco="-1")
        with self.assertRaises(ErroDeNegocio):
            self.novo_produto(nome="   ")
        with self.assertRaises(ErroDeNegocio):
            self.novo_produto(qtd="abc")

    def test_ct04_consultar_por_nome_e_codigo(self):
        self.novo_produto(codigo="A1", nome="Caderno universitário")
        self.novo_produto(codigo="B2", nome="Caneta azul")
        self.assertEqual(len(services.listar_produtos(self.conn, "cader")), 1)
        self.assertEqual(len(services.listar_produtos(self.conn, "B2")), 1)
        self.assertEqual(len(services.listar_produtos(self.conn)), 2)
        self.assertEqual(len(services.listar_produtos(self.conn, "inexistente")), 0)

    def test_ct05_editar_produto_sem_alterar_saldo(self):
        pid = self.novo_produto()
        services.editar_produto(self.conn, pid, {
            "codigo": "P001", "nome": "Caderno 200 fls", "categoria_id": self.cat,
            "preco": "12,00", "estoque_minimo": 5,
        })
        produto = services.obter_produto(self.conn, pid)
        self.assertEqual(produto["nome"], "Caderno 200 fls")
        self.assertEqual(produto["preco"], 12.0)
        self.assertEqual(produto["quantidade"], 10)  # RN07

    def test_ct06_exclusao_respeita_saldo(self):
        pid = self.novo_produto(qtd=3)
        with self.assertRaises(ErroDeNegocio):  # RN04
            services.excluir_produto(self.conn, pid)
        services.registrar_movimentacao(self.conn, pid, "SAIDA", 3, "venda")
        services.excluir_produto(self.conn, pid)
        with self.assertRaises(ErroDeNegocio):
            services.obter_produto(self.conn, pid)


class TestMovimentacoes(BaseTeste):
    def test_ct07_entrada_aumenta_saldo(self):
        pid = self.novo_produto(qtd=5)
        saldo = services.registrar_movimentacao(self.conn, pid, "ENTRADA", 7, "compra")
        self.assertEqual(saldo, 12)

    def test_ct08_saida_acima_do_saldo_e_bloqueada(self):
        pid = self.novo_produto(qtd=5)
        with self.assertRaises(ErroDeNegocio) as ctx:
            services.registrar_movimentacao(self.conn, pid, "SAIDA", 6)  # RN02
        self.assertIn("Saldo insuficiente", str(ctx.exception))
        self.assertEqual(services.obter_produto(self.conn, pid)["quantidade"], 5)
        self.assertEqual(len(services.listar_movimentacoes(self.conn, pid)), 1)  # sem registro novo

    def test_ct09_saida_valida_reduz_saldo_e_gera_historico(self):
        pid = self.novo_produto(qtd=10)
        saldo = services.registrar_movimentacao(self.conn, pid, "SAIDA", 4, "venda")
        self.assertEqual(saldo, 6)
        historico = services.listar_movimentacoes(self.conn, pid)
        self.assertEqual(historico[0]["tipo"], "SAIDA")
        self.assertEqual(historico[0]["quantidade"], 4)
        self.assertEqual(historico[0]["motivo"], "venda")

    def test_ct13_quantidade_de_movimentacao_deve_ser_positiva(self):
        pid = self.novo_produto()
        for invalida in ("0", "-2", "x", ""):
            with self.assertRaises(ErroDeNegocio):
                services.registrar_movimentacao(self.conn, pid, "ENTRADA", invalida)

    def test_ct10_alerta_de_estoque_baixo(self):
        baixo = self.novo_produto(codigo="B", nome="Borracha", qtd=2, minimo=5)
        self.novo_produto(codigo="C", nome="Caneta", qtd=50, minimo=5)
        alertas = services.produtos_estoque_baixo(self.conn)
        self.assertEqual([a["id"] for a in alertas], [baixo])  # RN05
        self.assertEqual(services.resumo(self.conn)["em_alerta"], 1)
        services.registrar_movimentacao(self.conn, baixo, "ENTRADA", 10)
        self.assertEqual(services.produtos_estoque_baixo(self.conn), [])


class TestDesempenho(BaseTeste):
    def test_ct15_desempenho_listagem_1000_produtos(self):
        import time
        for i in range(1000):
            self.novo_produto(codigo=f"COD{i:04d}", nome=f"Produto {i}", qtd=i % 50, minimo=10)
        inicio = time.perf_counter()
        lista = services.listar_produtos(self.conn)
        busca = services.listar_produtos(self.conn, "Produto 99")
        duracao = time.perf_counter() - inicio
        self.assertEqual(len(lista), 1000)
        self.assertGreater(len(busca), 0)
        self.assertLess(duracao, 2.0)  # RNF01


class TestRegressao(BaseTeste):
    def test_ct16_valores_gigantes_sao_recusados_sem_excecao(self):
        pid = self.novo_produto()
        with self.assertRaises(ErroDeNegocio):
            services.registrar_movimentacao(self.conn, pid, "ENTRADA", str(10**30))
        with self.assertRaises(ErroDeNegocio):
            self.novo_produto(codigo="G1", preco="1e12")

    def test_ct17_busca_trata_curingas_como_texto(self):
        self.novo_produto(codigo="A1", nome="Caderno")
        self.novo_produto(codigo="A2", nome="Desconto 50% off")
        self.assertEqual(len(services.listar_produtos(self.conn, "%")), 1)
        self.assertEqual(len(services.listar_produtos(self.conn, "_")), 0)


class TestCategorias(BaseTeste):
    def test_ct11_categoria_duplicada_e_bloqueada(self):
        with self.assertRaises(ErroDeNegocio):
            services.criar_categoria(self.conn, "papelaria")  # RN06
        with self.assertRaises(ErroDeNegocio):
            services.criar_categoria(self.conn, "  ")
        services.criar_categoria(self.conn, "Limpeza")
        self.assertEqual(len(services.listar_categorias(self.conn)), 2)


if __name__ == "__main__":
    unittest.main()
