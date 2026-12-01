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


if __name__ == "__main__":
    unittest.main()
