"""Teste de integração da interface web (rotas HTTP + banco real em arquivo temporário)."""
import os
import tempfile
import unittest

from app import create_app


class TestInterface(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "teste",
            "DATABASE": os.path.join(self.pasta.name, "teste.db"),
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.pasta.cleanup()

    def test_ct12_fluxo_completo_pela_interface(self):
        # cadastra categoria
        r = self.client.post("/categorias", data={"nome": "Papelaria"}, follow_redirects=True)
        self.assertIn("Categoria cadastrada com sucesso", r.get_data(as_text=True))
        # cadastra produto
        r = self.client.post("/produtos/novo", data={
            "codigo": "P1", "nome": "Caderno", "categoria_id": "1",
            "preco": "9,90", "estoque_minimo": "2", "quantidade": "5",
        }, follow_redirects=True)
        html = r.get_data(as_text=True)
        self.assertIn("Produto cadastrado com sucesso", html)
        self.assertIn("Caderno", html)
        # saída acima do saldo mostra erro ao usuário
        r = self.client.post("/movimentar", data={
            "produto_id": "1", "tipo": "SAIDA", "quantidade": "99", "motivo": "teste"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Saldo insuficiente", r.get_data(as_text=True))
        # saída válida
        r = self.client.post("/movimentar", data={
            "produto_id": "1", "tipo": "SAIDA", "quantidade": "4", "motivo": "venda"},
            follow_redirects=True)
        self.assertIn("Novo saldo: 1", r.get_data(as_text=True))
        # painel mostra alerta (saldo 1 <= mínimo 2) e histórico lista as movimentações
        self.assertIn("Caderno", self.client.get("/").get_data(as_text=True))
        historico = self.client.get("/movimentacoes").get_data(as_text=True)
        self.assertIn("venda", historico)
        self.assertIn("Estoque inicial", historico)

    def test_ct14_paginas_principais_respondem(self):
        for rota in ("/", "/produtos", "/categorias", "/movimentar", "/movimentacoes"):
            self.assertEqual(self.client.get(rota).status_code, 200, rota)

    def _preparar(self):
        self.client.post("/categorias", data={"nome": "Geral"})
        self.client.post("/produtos/novo", data={
            "codigo": "P1", "nome": "Caneta", "categoria_id": "1",
            "preco": "2,50", "estoque_minimo": "1", "quantidade": "3"})

    def test_ct18_editar_e_excluir_pela_interface(self):
        self._preparar()
        self.assertEqual(self.client.get("/produtos/1/editar").status_code, 200)
        r = self.client.post("/produtos/1/editar", data={
            "codigo": "P1", "nome": "Caneta azul", "categoria_id": "1",
            "preco": "3,00", "estoque_minimo": "1"}, follow_redirects=True)
        self.assertIn("Produto atualizado com sucesso", r.get_data(as_text=True))
        r = self.client.post("/produtos/1/editar", data={
            "codigo": "", "nome": "x", "categoria_id": "1", "preco": "1"})
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/produtos/1/excluir", follow_redirects=True)
        self.assertIn("ainda há 3 unidade", r.get_data(as_text=True))  # RN04
        self.client.post("/movimentar", data={
            "produto_id": "1", "tipo": "SAIDA", "quantidade": "3"})
        r = self.client.post("/produtos/1/excluir", follow_redirects=True)
        self.assertIn("Produto excluído com sucesso", r.get_data(as_text=True))
        r = self.client.get("/produtos/1/editar", follow_redirects=True)
        self.assertIn("Produto não encontrado", r.get_data(as_text=True))

    def test_ct19_entradas_invalidas_nas_rotas(self):
        self._preparar()
        self.assertIn("Filtro de categoria inválido",
                      self.client.get("/produtos?categoria_id=abc").get_data(as_text=True))
        self.assertIn("Filtro de produto inválido",
                      self.client.get("/movimentacoes?produto_id=abc").get_data(as_text=True))
        self.assertEqual(self.client.get("/produtos?busca=Cane&categoria_id=1").status_code, 200)
        self.assertEqual(self.client.get("/movimentar?produto_id=1&tipo=SAIDA").status_code, 200)
        r = self.client.post("/categorias", data={"nome": "geral"})
        self.assertEqual(r.status_code, 400)  # RN06
        r = self.client.post("/produtos/novo", data={
            "codigo": "P1", "nome": "Dup", "categoria_id": "1", "preco": "1"})
        self.assertEqual(r.status_code, 400)  # RN01
        self.assertEqual(self.client.get("/rota-inexistente").status_code, 404)


if __name__ == "__main__":
    unittest.main()
