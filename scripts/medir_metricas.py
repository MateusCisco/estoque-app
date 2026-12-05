"""Mede métricas de manutenibilidade do código (somente biblioteca padrão do Python).

Uso: python scripts/medir_metricas.py     (imprime JSON)
Mede: cobertura de linhas dos testes (módulo trace), complexidade ciclomática
aproximada por função, linhas de código, linhas acima de 100 colunas e docstrings.
"""
import ast
import glob
import json
import os
import sys
import trace
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)


def linhas_de_docstring(arvore):
    ignoradas = set()
    for no in ast.walk(arvore):
        if isinstance(no, (ast.Module, ast.FunctionDef, ast.ClassDef)) and no.body:
            primeiro = no.body[0]
            if (isinstance(primeiro, ast.Expr) and isinstance(primeiro.value, ast.Constant)
                    and isinstance(primeiro.value.value, str)):
                ignoradas.update(range(primeiro.lineno, primeiro.end_lineno + 1))
    return ignoradas


def cobertura():
    rastreador = trace.Trace(count=1, trace=0, ignoredirs=[sys.prefix, sys.exec_prefix])
    suite = unittest.defaultTestLoader.discover("tests")
    rastreador.runfunc(unittest.TextTestRunner(stream=open(os.devnull, "w")).run, suite)
    contagem = rastreador.results().counts
    por_modulo, total_ok, total = {}, 0, 0
    for arquivo in sorted(glob.glob("app/*.py")):
        absoluto = os.path.abspath(arquivo)
        arvore = ast.parse(open(arquivo, encoding="utf-8").read())
        ignoradas = linhas_de_docstring(arvore)
        linhas = [n for n in trace._find_executable_linenos(absoluto) if n not in ignoradas]
        ok = [n for n in linhas if contagem.get((absoluto, n), 0) > 0]
        por_modulo[arquivo.replace("\\", "/")] = [len(ok), len(linhas)]
        total_ok += len(ok)
        total += len(linhas)
    return por_modulo, total_ok, total


def complexidade():
    class Visitante(ast.NodeVisitor):
        def __init__(self):
            self.n = 1

        def generic_visit(self, no):
            if isinstance(no, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp,
                               ast.comprehension)):
                self.n += 1
            if isinstance(no, ast.BoolOp):
                self.n += len(no.values) - 1
            super().generic_visit(no)

    funcoes = []
    for arquivo in sorted(glob.glob("app/*.py")):
        for no in ast.walk(ast.parse(open(arquivo, encoding="utf-8").read())):
            if isinstance(no, ast.FunctionDef):
                v = Visitante()
                for instrucao in no.body:
                    v.visit(instrucao)
                funcoes.append((v.n, arquivo.replace("\\", "/"), no.name))
    return sorted(funcoes, reverse=True)


def linhas_codigo(padrao):
    total = 0
    for arquivo in glob.glob(padrao):
        for linha in open(arquivo, encoding="utf-8"):
            if linha.strip() and not linha.strip().startswith(("#", "{#")):
                total += 1
    return total


if __name__ == "__main__":
    por_modulo, ok, total = cobertura()
    funcs = complexidade()
    publicas = comdoc = 0
    for arquivo in glob.glob("app/*.py"):
        for no in ast.walk(ast.parse(open(arquivo, encoding="utf-8").read())):
            if isinstance(no, ast.FunctionDef) and not no.name.startswith("_"):
                publicas += 1
                comdoc += 1 if ast.get_docstring(no) else 0
    longas = sum(1 for f in glob.glob("app/*.py") + glob.glob("tests/*.py")
                 for linha in open(f, encoding="utf-8") if len(linha.rstrip("\n")) > 100)
    modulos = glob.glob("app/*.py")
    modulos_doc = sum(1 for f in modulos if ast.get_docstring(ast.parse(open(f, encoding="utf-8").read())))
    codigo_rn = open("app/services.py", encoding="utf-8").read()
    print(json.dumps({
        "cobertura_modulos": por_modulo, "cobertura_ok": ok, "cobertura_total": total,
        "cobertura_pct": round(100 * ok / total, 1),
        "complexidade_media": round(sum(f[0] for f in funcs) / len(funcs), 1),
        "complexidade_max": funcs[0][0], "complexidade_top": funcs[:3], "funcoes": len(funcs),
        "loc_app": linhas_codigo("app/*.py"), "loc_testes": linhas_codigo("tests/*.py"),
        "loc_templates": linhas_codigo("app/templates/*.html"),
        "linhas_longas": longas, "funcoes_publicas": publicas, "funcoes_com_docstring": comdoc,
        "modulos": len(modulos), "modulos_com_docstring": modulos_doc,
        "rn_marcadas": sum(1 for i in range(1, 8) if f"RN0{i}" in codigo_rn),
    }, ensure_ascii=False, indent=2))
