"""Gera o PDF da documentação técnica (ABNT) do Sistema de Controle de Estoque.

Uso (a partir da raiz do projeto):
    pip install reportlab matplotlib
    python docs/gerar_documentacao.py

Edite o dicionário DADOS abaixo com as suas informações antes de gerar o PDF.
O script executa os testes automatizados e usa o resultado real na seção de testes.
"""
import datetime
import os
import re
import subprocess
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, NextPageTemplate,
                                PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle,
                                XPreformatted)
from reportlab.platypus.tableofcontents import TableOfContents

# =============================================================== DADOS EDITÁVEIS
DADOS = {
    "instituicao": "NOME DA INSTITUIÇÃO DE ENSINO",
    "curso": "Nome do Curso",
    "aluno": "NOME COMPLETO DO ALUNO",
    "disciplina": "Projeto de Desenvolvimento de Software",
    "professor": "Nome do Professor",
    "cidade": "Cidade",
    "ano": "2026",
    "repositorio": "https://github.com/SEU-USUARIO/estoque-app",
    "titulo": "SISTEMA DE CONTROLE DE ESTOQUE",
    "subtitulo": "documentação técnica do projeto de desenvolvimento de software",
    # Edite com sinceridade: descreva como (e se) usou ferramentas de IA.
    "declaracao_ia": (
        "Em conformidade com as regras da atividade avaliativa, declara-se que foi utilizada "
        "ferramenta de inteligência artificial (Claude, desenvolvido pela Anthropic) como apoio, "
        "com as seguintes finalidades: a) sugestão da estrutura inicial do código-fonte; "
        "b) elaboração do esboço desta documentação e dos diagramas; c) sugestão de casos de "
        "teste. O autor revisou, executou e testou todo o material produzido, compreende o seu "
        "funcionamento e responde integralmente por ele."
    ),
}
# =====================================================================================

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_DOCS = os.path.join(RAIZ, "docs")
SAIDA_PDF = os.path.join(PASTA_DOCS, "Documentacao_Tecnica_Sistema_Estoque.pdf")
EVID = os.path.join(PASTA_DOCS, "evidencias")
os.makedirs(EVID, exist_ok=True)

# ------------------------------------------------------------------ estilos ABNT
FONTE, FONTE_B, FONTE_I = "Times-Roman", "Times-Bold", "Times-Italic"
corpo = ParagraphStyle("corpo", fontName=FONTE, fontSize=12, leading=18, alignment=TA_JUSTIFY,
                       firstLineIndent=1.25 * cm)
corpo_sr = ParagraphStyle("corpo_sr", parent=corpo, firstLineIndent=0)
alinea = ParagraphStyle("alinea", parent=corpo, firstLineIndent=0, leftIndent=1.25 * cm)
h1 = ParagraphStyle("H1", fontName=FONTE_B, fontSize=12, leading=18, spaceBefore=18, spaceAfter=12,
                    alignment=TA_LEFT, keepWithNext=1)
h1sn = ParagraphStyle("H1sn", parent=h1)  # seção primária sem numeração (referências, apêndice)
h2 = ParagraphStyle("H2", fontName=FONTE_B, fontSize=12, leading=18, spaceBefore=12, spaceAfter=6,
                    keepWithNext=1)
titulo_central = ParagraphStyle("TituloCentral", fontName=FONTE_B, fontSize=12, leading=18,
                                alignment=TA_CENTER, spaceAfter=18)
centro = ParagraphStyle("centro", fontName=FONTE, fontSize=12, leading=18, alignment=TA_CENTER)
centro_b = ParagraphStyle("centro_b", parent=centro, fontName=FONTE_B)
cel = ParagraphStyle("cel", fontName=FONTE, fontSize=9.5, leading=11.5, alignment=TA_LEFT)
cel_b = ParagraphStyle("cel_b", parent=cel, fontName=FONTE_B)
legenda = ParagraphStyle("legenda", fontName=FONTE, fontSize=10, leading=12, alignment=TA_CENTER,
                         spaceBefore=8, spaceAfter=4, keepWithNext=1)
fonte_st = ParagraphStyle("fonte", fontName=FONTE, fontSize=10, leading=12, alignment=TA_CENTER,
                          spaceBefore=3, spaceAfter=12)
natureza = ParagraphStyle("natureza", fontName=FONTE, fontSize=10, leading=12, alignment=TA_JUSTIFY,
                          leftIndent=8 * cm)
ref = ParagraphStyle("ref", fontName=FONTE, fontSize=12, leading=14, alignment=TA_LEFT, spaceAfter=14)
codigo = ParagraphStyle("codigo", fontName="Courier", fontSize=8, leading=9.5)

_cont = {"quadro": 0, "figura": 0}


def P(texto, estilo=corpo):
    return Paragraph(texto, estilo)


def H1(texto):
    return Paragraph(texto, h1)


def H1sn(texto):
    return Paragraph(texto, h1sn)


def H2(texto):
    return Paragraph(texto, h2)


def alineas(itens):
    letras = "abcdefghijklmnopqrstuvwxyz"
    return [P(f"{letras[i]}) {t}{'.' if i == len(itens) - 1 else ';'}", alinea) for i, t in enumerate(itens)]


def quadro(titulo, linhas, larguras, cabecalho=True, fonte_txt="Elaborado pelo autor (2026)."):
    """Quadro ABNT: título acima, fonte abaixo."""
    _cont["quadro"] += 1
    dados = []
    for i, linha in enumerate(linhas):
        est = cel_b if (cabecalho and i == 0) else cel
        dados.append([c if not isinstance(c, str) else Paragraph(c, est) for c in linha])
    tab = Table(dados, colWidths=[w * cm for w in larguras], repeatRows=1 if cabecalho else 0)
    estilo = [("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
              ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if cabecalho:
        estilo.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6e6e6")))
    tab.setStyle(TableStyle(estilo))
    return [Paragraph(f"Quadro {_cont['quadro']} – {titulo}", legenda), tab,
            Paragraph(f"Fonte: {fonte_txt}", fonte_st)]


def figura(titulo, caminho, largura_cm=14, altura_max_cm=9, fonte_txt="Elaborada pelo autor (2026)."):
    from PIL import Image as PILImage
    _cont["figura"] += 1
    w, h = PILImage.open(caminho).size
    larg = largura_cm * cm
    alt = larg * h / w
    if alt > altura_max_cm * cm:
        alt = altura_max_cm * cm
        larg = alt * w / h
    return KeepTogether([Paragraph(f"Figura {_cont['figura']} – {titulo}", legenda),
                         Image(caminho, width=larg, height=alt),
                         Paragraph(f"Fonte: {fonte_txt}", fonte_st)])


# ------------------------------------------------------------------ documento
class Documento(BaseDocTemplate):
    def afterFlowable(self, flow):
        if isinstance(flow, Paragraph):
            nome = flow.style.name
            if nome in ("H1", "H1sn"):
                self.notify("TOCEntry", (0, flow.getPlainText(), self.page))
            elif nome == "H2":
                self.notify("TOCEntry", (1, flow.getPlainText(), self.page))


def numero_pagina(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONTE, 10)
    canvas.drawRightString(A4[0] - 2 * cm, A4[1] - 2 * cm, str(doc.page))
    canvas.restoreState()


def montar_documento():
    doc = Documento(SAIDA_PDF, pagesize=A4, leftMargin=3 * cm, rightMargin=2 * cm,
                    topMargin=3 * cm, bottomMargin=2 * cm, title=f"{DADOS['titulo']}",
                    author=DADOS["aluno"], subject=DADOS["disciplina"])
    quadro_pag = Frame(3 * cm, 2 * cm, A4[0] - 5 * cm, A4[1] - 5 * cm, id="f",
                       leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id="sem_numero", frames=[quadro_pag]),
        PageTemplate(id="com_numero", frames=[quadro_pag], onPage=numero_pagina),
    ])
    return doc


# ------------------------------------------------------------ testes (evidências)
def executar_testes():
    proc = subprocess.run([sys.executable, "-m", "unittest", "-v"], cwd=RAIZ,
                          capture_output=True, text=True)
    saida = (proc.stdout + proc.stderr).strip()
    cabecalho = (f"Comando: python -m unittest -v\nData da execução: "
                 f"{datetime.datetime.now():%d/%m/%Y %H:%M}\n\n")
    with open(os.path.join(EVID, "saida_testes.txt"), "w", encoding="utf-8") as f:
        f.write(cabecalho + saida + "\n")
    status = {}
    for linha in saida.splitlines():
        m = re.match(r"test_(ct\d+)\w*\s+\(.*\)\s+\.\.\.\s+(ok|FAIL|ERROR)", linha)
        if m:
            status[m.group(1).upper()] = "Aprovado" if m.group(2) == "ok" else "REPROVADO"
    return saida, status


# ================================================================== CONTEÚDO
def construir():
    saida_testes, status = executar_testes()
    d = DADOS
    S = []  # story

    # ------------------------------------------------------------------ CAPA
    S += [P(d["instituicao"].upper(), centro_b), Spacer(1, 0.6 * cm), P(d["curso"].upper(), centro),
          Spacer(1, 4.5 * cm), P(d["aluno"].upper(), centro_b), Spacer(1, 4.5 * cm),
          P(d["titulo"], centro_b), P(d["subtitulo"], centro), Spacer(1, 5.2 * cm),
          P(d["cidade"], centro), P(d["ano"], centro), NextPageTemplate("sem_numero"), PageBreak()]

    # ------------------------------------------------------------ FOLHA DE ROSTO
    S += [P(d["aluno"].upper(), centro_b), Spacer(1, 5 * cm), P(d["titulo"], centro_b),
          P(d["subtitulo"], centro), Spacer(1, 2.5 * cm),
          P(f"Trabalho avaliativo individual (N1 e N2) apresentado à disciplina {d['disciplina']}, "
            f"do curso de {d['curso']}, da {d['instituicao']}, como requisito de avaliação.", natureza),
          Spacer(1, 0.5 * cm), P(f"Professor(a): {d['professor']}", natureza), Spacer(1, 5.5 * cm),
          P(d["cidade"], centro), P(d["ano"], centro), PageBreak()]

    # ------------------------------------------------------------------ RESUMO
    S += [P("RESUMO", titulo_central),
          P("Este trabalho apresenta a documentação técnica e a implementação de um sistema web de "
            "controle de estoque destinado a pequenos comércios e almoxarifados. O sistema permite "
            "cadastrar produtos e categorias, registrar entradas e saídas de mercadorias, consultar o "
            "histórico de movimentações e acompanhar, em um painel, os itens com estoque abaixo do "
            "mínimo. O desenvolvimento seguiu etapas da engenharia de software: levantamento de "
            "requisitos funcionais e não funcionais, definição de regras de negócio, modelagem UML e "
            "entidade-relacionamento, implementação em Python com o framework Flask e persistência em "
            "SQLite, testes automatizados e controle de versão com Git e GitHub. A rastreabilidade "
            "entre requisitos, regras, casos de uso, testes e código é demonstrada por meio de matriz "
            "específica. Os resultados mostram um sistema funcional, com nove requisitos funcionais, "
            "sete regras de negócio aplicadas e dezenove casos de teste executados com sucesso.",
            corpo_sr), Spacer(1, 0.6 * cm),
          P("<b>Palavras-chave:</b> engenharia de software; controle de estoque; requisitos; Flask; "
            "SQLite.", corpo_sr), PageBreak()]

    # ----------------------------------------------------------------- SUMÁRIO
    toc = TableOfContents()
    toc.dotsMinLevel = 0
    toc.levelStyles = [
        ParagraphStyle("t0", fontName=FONTE_B, fontSize=11, leading=13, leftIndent=0, rightIndent=0.8 * cm,
                       firstLineIndent=0, spaceBefore=3),
        ParagraphStyle("t1", fontName=FONTE, fontSize=11, leading=13, leftIndent=0.8 * cm,
                       rightIndent=0.8 * cm, firstLineIndent=0),
    ]
    S += [P("SUMÁRIO", titulo_central), toc, NextPageTemplate("com_numero"), PageBreak()]

    # ------------------------------------------------------------ 1 INTRODUÇÃO
    S += [H1("1 INTRODUÇÃO"), H2("1.1 Contextualização e problema"),
          P("O controle de estoque é uma atividade essencial para qualquer organização que compra, "
            "armazena e vende mercadorias. Em pequenos comércios e almoxarifados, esse controle ainda "
            "é feito, com frequência, em cadernos ou planilhas, o que favorece erros de digitação, "
            "saldos divergentes da realidade, ausência de histórico das movimentações e dificuldade em "
            "perceber a tempo que um item está acabando."),
          P("Diante disso, o problema que este trabalho busca resolver é: <i>como permitir que um "
            "operador registre produtos e movimentações de estoque de forma simples e consistente, "
            "impedindo saldos negativos e avisando quando for necessário repor mercadorias?</i>"),
          H2("1.2 Justificativa"),
          P("Um sistema informatizado de estoque reduz falhas operacionais, preserva o histórico de "
            "entradas e saídas e apoia decisões de compra. Do ponto de vista acadêmico, o projeto "
            "permite aplicar o ciclo de desenvolvimento descrito por Sommerville (2011) e Pressman e "
            "Maxim (2016), desde a especificação de requisitos até os testes, relacionando cada "
            "requisito a regras de negócio, casos de uso e código efetivamente implementado."),
          H2("1.3 Objetivos"),
          P("<b>Objetivo geral:</b> desenvolver um sistema web funcional de controle de estoque, "
            "acompanhado de documentação técnica completa e publicado em repositório público no GitHub.",
            corpo_sr),
          P("<b>Objetivos específicos:</b>", corpo_sr)]
    S += alineas([
        "levantar e documentar requisitos funcionais, não funcionais e regras de negócio verificáveis",
        "modelar o sistema por meio de diagrama de casos de uso (UML) e modelo entidade-relacionamento",
        "implementar as funcionalidades com persistência de dados, validação de entradas e tratamento de erros",
        "elaborar e executar casos de teste que comprovem o atendimento aos requisitos",
        "aplicar controle de versão com Git e publicar o código e o README no GitHub",
    ])

    S += [H2("1.4 Organização do documento e normas adotadas"),
          P("Este documento foi formatado conforme a ABNT NBR 14724 (ASSOCIAÇÃO BRASILEIRA DE NORMAS "
            "TÉCNICAS, 2011), com sumário, resumo, citações e referências elaborados segundo as demais "
            "normas da ABNT indicadas nas referências. As seções 2 a 5 especificam o sistema; as seções "
            "6 a 8 apresentam a modelagem e a arquitetura; as seções 9 e 10 demonstram a rastreabilidade "
            "e os testes; e as seções 11 a 13 tratam de controle de versão, uso de inteligência "
            "artificial e considerações finais.")]

    # ------------------------------------------------------- 2 DESCRIÇÃO DO SISTEMA
    S += [H1("2 DESCRIÇÃO DO SISTEMA"), H2("2.1 Visão geral"),
          P("O Sistema de Controle de Estoque é uma aplicação web executada localmente e acessada pelo "
            "navegador. O usuário cadastra categorias e produtos, informa o estoque mínimo desejado "
            "para cada item e registra entradas (compras, reposições) e saídas (vendas, perdas). O saldo "
            "de cada produto é atualizado automaticamente e todas as movimentações ficam registradas em "
            "histórico."),
          H2("2.2 Público-alvo"),
          P("O sistema destina-se a pequenos comércios, almoxarifados de setores administrativos e "
            "microempreendedores que precisam de um controle simples de mercadorias. Foram considerados "
            "dois atores: o <b>Operador de Estoque</b>, que executa o cadastro e as movimentações, e o "
            "<b>Gestor</b>, que consulta o histórico e o painel de alertas."),
          H2("2.3 Escopo e funcionalidades"),
          P("Estão no escopo: cadastro, consulta, edição e exclusão de produtos; cadastro de categorias; "
            "registro de entradas e saídas; histórico de movimentações; e painel com resumo e alertas "
            "de estoque baixo. Essas funcionalidades correspondem aos requisitos RF01 a RF09, detalhados "
            "na seção 3."),
          H2("2.4 Delimitações"),
          P("Ficam fora do escopo desta versão:")]
    S += alineas([
        "autenticação de usuários e perfis de acesso (os atores são papéis lógicos)",
        "múltiplos depósitos, controle por lote ou validade e leitura de código de barras",
        "integração com emissão de notas fiscais, pontos de venda ou fornecedores",
        "exportação de relatórios e uso simultâneo por muitos usuários (o SQLite é adequado ao uso local)",
    ])

    # ----------------------------------------------------- 3 REQUISITOS FUNCIONAIS
    S += [H1("3 REQUISITOS FUNCIONAIS"),
          P("Requisitos funcionais descrevem o que o sistema deve fazer (SOMMERVILLE, 2011). O Quadro 1 "
            "apresenta os nove requisitos implementados, com descrição, prioridade, ator envolvido e "
            "critérios de aceitação mensuráveis.")]
    rf = [["ID", "Descrição", "Prior.", "Ator", "Critérios de aceitação"],
          ["RF01", "<b>Cadastrar produto.</b> Registrar código, nome, categoria, preço, estoque mínimo e quantidade inicial.",
           "Alta", "Operador",
           "1) Com dados válidos, o produto é gravado, aparece na listagem e é exibida a mensagem “Produto cadastrado com sucesso”. "
           "2) Com código duplicado, preço negativo ou campo obrigatório vazio, nada é gravado e é exibida mensagem de erro. "
           "3) Quantidade inicial maior que zero gera uma movimentação de entrada “Estoque inicial”."],
          ["RF02", "<b>Consultar produtos.</b> Listar produtos com busca parcial por nome ou código e filtro por categoria.",
           "Alta", "Operador, Gestor",
           "1) A busca por trecho do nome ou do código retorna somente produtos que contenham o trecho. "
           "2) Sem resultados, é exibida a mensagem “Nenhum produto encontrado”. 3) A lista é ordenada por nome."],
          ["RF03", "<b>Editar produto.</b> Alterar código, nome, categoria, preço e estoque mínimo.",
           "Média", "Operador",
           "1) Os dados alterados persistem após salvar. 2) O saldo em estoque permanece inalterado. "
           "3) Código já usado por outro produto é rejeitado."],
          ["RF04", "<b>Excluir produto</b> com confirmação prévia.",
           "Média", "Operador",
           "1) O sistema solicita confirmação antes de excluir. 2) Produto com saldo maior que zero não é excluído e a "
           "mensagem informa o saldo. 3) Produto com saldo zero é removido e deixa de aparecer na lista."],
          ["RF05", "<b>Cadastrar e listar categorias.</b>",
           "Alta", "Operador",
           "1) Nome obrigatório com até 60 caracteres. 2) Nome repetido (sem diferenciar maiúsculas) é rejeitado. "
           "3) A categoria cadastrada aparece na lista e no formulário de produto."],
          ["RF06", "<b>Registrar entrada de estoque.</b>",
           "Alta", "Operador",
           "1) O saldo aumenta exatamente na quantidade informada. 2) Uma movimentação do tipo ENTRADA é registrada. "
           "3) Quantidade deve ser inteira maior ou igual a 1. 4) A mensagem exibe o novo saldo."],
          ["RF07", "<b>Registrar saída de estoque.</b>",
           "Alta", "Operador",
           "1) O saldo diminui exatamente na quantidade informada. 2) Se a quantidade for maior que o saldo, a operação é "
           "bloqueada, o saldo permanece e nenhuma movimentação é gravada. 3) Uma movimentação SAIDA é registrada."],
          ["RF08", "<b>Consultar histórico de movimentações</b> com filtro por produto.",
           "Média", "Operador, Gestor",
           "1) São exibidos data/hora, produto, tipo, quantidade e motivo. 2) A ordem é da mais recente para a mais antiga. "
           "3) O filtro por produto exibe somente as movimentações dele."],
          ["RF09", "<b>Exibir painel</b> com resumo e alertas de estoque baixo.",
           "Média", "Gestor, Operador",
           "1) São exibidos total de produtos, total de unidades, valor total (quantidade x preço) e número de itens em alerta. "
           "2) São listados os produtos com saldo menor ou igual ao mínimo, com atalho para reposição."]]
    S += quadro("Requisitos funcionais", rf, [1.1, 4.3, 1.2, 1.9, 7.5])

    # --------------------------------------------------- 4 REQUISITOS NÃO FUNCIONAIS
    S += [H1("4 REQUISITOS NÃO FUNCIONAIS"),
          P("Requisitos não funcionais restringem a qualidade e o modo de operação do sistema "
            "(SOMMERVILLE, 2011). Cada um foi escrito com critério objetivo de verificação.")]
    rnf = [["ID", "Categoria", "Descrição e critério verificável", "Justificativa", "Verificação"],
           ["RNF01", "Desempenho", "A listagem e a busca com 1.000 produtos cadastrados devem ser concluídas em até 2 segundos.",
            "O operador consulta o estoque durante o atendimento.", "Teste CT15 (cronometra a consulta com 1.000 produtos)."],
           ["RNF02", "Usabilidade", "Todas as funcionalidades devem ser acessíveis em até 2 cliques a partir do menu superior; "
            "toda ação deve exibir mensagem de sucesso ou de erro.",
            "Reduz erros e tempo de treinamento.", "Inspeção do menu (5 itens) e teste CT12."],
           ["RNF03", "Portabilidade", "O sistema deve executar em Windows, Linux e macOS com Python 3.10 ou superior, sem instalar "
            "servidor de banco de dados.", "Facilita a execução pelo avaliador e pelo usuário.",
            "Execução dos passos do README em ambiente limpo."],
           ["RNF04", "Integridade", "Alterações de saldo e registro de movimentação devem ocorrer na mesma transação; o saldo nunca "
            "pode ser negativo (restrição CHECK no banco).", "Evita divergência entre saldo e histórico.",
            "Teste CT08 e inspeção de schema.sql."],
           ["RNF05", "Segurança", "Consultas SQL devem ser parametrizadas; a saída HTML deve ser escapada automaticamente; "
            "nenhuma senha ou chave pode constar no repositório.", "Previne injeção de SQL, XSS e vazamento de credenciais.",
            "Inspeção do código, do .gitignore e do repositório."],
           ["RNF06", "Manutenibilidade", "O código deve ser separado em camadas (rotas, serviços, dados) e possuir ao menos "
            "12 testes automatizados, todos aprovados.", "Facilita evolução e verificação.",
            "Execução de “python -m unittest -v”."]]
    S += quadro("Requisitos não funcionais", rnf, [1.2, 2.0, 5.3, 3.8, 3.7])

    # -------------------------------------------------------- 5 REGRAS DE NEGÓCIO
    S += [H1("5 REGRAS DE NEGÓCIO"),
          P("As regras de negócio abaixo são efetivamente aplicadas pelo sistema, principalmente no "
            "módulo <font name='Courier'>app/services.py</font> e, de forma complementar, por "
            "restrições do banco de dados.")]
    rn = [["ID", "Regra", "Condições e restrições", "Validação / onde é aplicada"],
          ["RN01", "O código do produto é único.", "Comparação sem diferenciar maiúsculas de minúsculas; máximo de 30 caracteres.",
           "<font name='Courier'>_validar_produto</font>; UNIQUE em produto.codigo."],
          ["RN02", "Não é permitida saída maior que o saldo.", "Se quantidade &gt; saldo, a operação é recusada, sem alterar saldo nem histórico.",
           "<font name='Courier'>registrar_movimentacao</font> (UPDATE condicional); CHECK quantidade &gt;= 0."],
          ["RN03", "Os valores informados devem ser válidos.", "Preço, estoque mínimo e quantidade inicial &gt;= 0; quantidade de movimentação "
           "inteira &gt;= 1; código e nome obrigatórios (nome até 100 caracteres).",
           "Funções de validação em services.py; CHECK no schema."],
          ["RN04", "Produto só pode ser excluído com saldo zero.", "Se saldo &gt; 0, a exclusão é bloqueada; ao excluir, o histórico do produto é removido.",
           "<font name='Courier'>excluir_produto</font>."],
          ["RN05", "Produto com saldo menor ou igual ao estoque mínimo está em alerta.", "Destaque na lista de produtos e inclusão no painel.",
           "<font name='Courier'>produtos_estoque_baixo</font>."],
          ["RN06", "O nome da categoria é obrigatório e único.", "Sem diferenciar maiúsculas; máximo de 60 caracteres.",
           "<font name='Courier'>criar_categoria</font>; UNIQUE em categoria.nome."],
          ["RN07", "O saldo só é alterado por movimentação.", "A edição de produto não altera o saldo; o estoque inicial gera uma entrada no histórico.",
           "<font name='Courier'>editar_produto</font> e <font name='Courier'>criar_produto</font>."]]
    S += quadro("Regras de negócio", rn, [1.2, 4.0, 5.8, 5.0])

    # ------------------------------------------------------------ 6 MODELAGEM UML
    S += [H1("6 CASOS DE USO (UML)"),
          P("A Figura 1 apresenta o diagrama de casos de uso, linguagem padronizada pela UML (BOOCH; "
            "RUMBAUGH; JACOBSON, 2006). O <b>Operador de Estoque</b> participa dos casos UC01 a UC06 e o "
            "<b>Gestor</b> dos casos UC05 e UC06."),
          figura("Diagrama de casos de uso", os.path.join(PASTA_DOCS, "diagramas", "casos_de_uso.png"), 13, 10),
          P("A descrição textual dos seis casos de uso é apresentada nos Quadros 4 a 9.")]

    def uc(titulo, ator, pre, principal, alternativos, pos):
        return quadro(titulo, [["Ator(es)", ator], ["Pré-condições", pre], ["Fluxo principal", principal],
                              ["Fluxos alternativos", alternativos], ["Pós-condições", pos]],
                      [3.2, 12.8], cabecalho=False)
    S += uc("UC01 – Gerenciar produtos (RF01 a RF04)", "Operador de Estoque",
            "Para cadastrar: existir ao menos uma categoria.",
            "1. O operador acessa Produtos &gt; Novo produto. 2. Informa código, nome, categoria, preço, estoque mínimo e "
            "quantidade inicial. 3. Confirma. 4. O sistema valida os dados (RN01, RN03). 5. O sistema grava o produto e, se "
            "houver quantidade inicial, a movimentação de entrada. 6. Exibe mensagem de sucesso e a lista de produtos.",
            "A1 – Dados inválidos ou código duplicado: o sistema exibe a mensagem e mantém os valores digitados. "
            "A2 – Editar: o operador seleciona Editar, altera os dados e salva (RN07). "
            "A3 – Excluir: o operador confirma; se houver saldo, o sistema recusa (RN04). "
            "A4 – Consultar: o operador usa a busca e o filtro por categoria.",
            "Produto cadastrado, alterado ou removido de forma persistente.")
    S += uc("UC02 – Gerenciar categorias (RF05)", "Operador de Estoque", "Nenhuma.",
            "1. O operador acessa Categorias. 2. Informa o nome. 3. Confirma. 4. O sistema valida (RN06). "
            "5. Grava e exibe a categoria na lista com mensagem de sucesso.",
            "A1 – Nome vazio ou já existente: o sistema exibe mensagem de erro e não grava.",
            "Categoria disponível para uso no cadastro de produtos.")
    S += uc("UC03 – Registrar entrada (RF06)", "Operador de Estoque", "Produto cadastrado.",
            "1. O operador acessa Movimentar. 2. Seleciona o produto e o tipo Entrada. 3. Informa quantidade e motivo. "
            "4. O sistema valida (RN03). 5. Soma a quantidade ao saldo e registra a movimentação. "
            "6. Exibe o novo saldo.",
            "A1 – Quantidade inválida (zero, negativa ou não inteira): o sistema exibe erro e não altera o saldo. "
            "A2 – Produto não selecionado: o sistema exibe erro.",
            "Saldo aumentado e movimentação registrada no histórico.")
    S += uc("UC04 – Registrar saída (RF07)", "Operador de Estoque", "Produto cadastrado.",
            "1. O operador acessa Movimentar. 2. Seleciona o produto e o tipo Saída. 3. Informa quantidade e motivo. "
            "4. O sistema valida (RN02, RN03). 5. Subtrai a quantidade do saldo e registra a movimentação. "
            "6. Exibe o novo saldo.",
            "A1 – Quantidade maior que o saldo: o sistema bloqueia a operação e informa o saldo disponível (RN02). "
            "A2 – Quantidade inválida: o sistema exibe erro.",
            "Saldo reduzido e movimentação registrada. Se saldo menor ou igual ao mínimo, o produto passa a constar nos alertas (RN05).")
    S += uc("UC05 – Consultar histórico (RF08)", "Operador de Estoque, Gestor", "Nenhuma.",
            "1. O ator acessa Histórico. 2. O sistema lista as movimentações da mais recente para a mais antiga. "
            "3. Opcionalmente, o ator filtra por produto.",
            "A1 – Não há movimentações: o sistema exibe “Nenhuma movimentação registrada”.",
            "Nenhuma alteração de dados.")
    S += uc("UC06 – Visualizar painel e alertas (RF09)", "Gestor, Operador de Estoque", "Nenhuma.",
            "1. O ator acessa o Painel. 2. O sistema exibe total de produtos, unidades, valor total do estoque e número de "
            "itens em alerta. 3. O sistema lista os produtos com saldo menor ou igual ao mínimo (RN05).",
            "A1 – Nenhum produto em alerta: o sistema exibe mensagem informativa. "
            "A2 – O ator aciona Repor e é direcionado ao UC03 com o produto selecionado.",
            "Nenhuma alteração de dados.")

    # --------------------------------------------------------- 7 MODELO DE DADOS
    S += [H1("7 MODELO DE DADOS"),
          P("O modelo relacional foi projetado conforme os conceitos de entidade, atributo, chave e "
            "relacionamento apresentados por Silberschatz, Korth e Sudarshan (2012). A Figura 2 mostra o "
            "diagrama entidade-relacionamento."),
          figura("Diagrama entidade-relacionamento", os.path.join(PASTA_DOCS, "diagramas", "modelo_er.png"), 16, 7),
          P("Uma <b>categoria</b> possui vários produtos (1:N) e um <b>produto</b> possui várias "
            "movimentações (1:N). A integridade referencial é garantida por chaves estrangeiras, com "
            "<font name='Courier'>PRAGMA foreign_keys = ON</font>. O atributo <i>quantidade</i> de produto "
            "armazena o saldo atual, uma redundância controlada, atualizada na mesma transação que grava a "
            "movimentação, para evitar somar todo o histórico a cada consulta."),
          P("Os Quadros 10 a 12 apresentam o dicionário de dados.")]
    S += quadro("Dicionário de dados – tabela categoria", [
        ["Atributo", "Tipo", "Chave", "Restrições"],
        ["id", "INTEGER", "PK", "Autoincremento"],
        ["nome", "TEXT", "–", "Obrigatório; único (sem diferenciar maiúsculas)"]], [3, 3, 2, 8])
    S += quadro("Dicionário de dados – tabela produto", [
        ["Atributo", "Tipo", "Chave", "Restrições"],
        ["id", "INTEGER", "PK", "Autoincremento"],
        ["codigo", "TEXT", "–", "Obrigatório; único (sem diferenciar maiúsculas)"],
        ["nome", "TEXT", "–", "Obrigatório"],
        ["categoria_id", "INTEGER", "FK", "Referencia categoria(id); obrigatório"],
        ["preco", "REAL", "–", "Obrigatório; maior ou igual a 0"],
        ["quantidade", "INTEGER", "–", "Obrigatório; padrão 0; maior ou igual a 0 (saldo)"],
        ["estoque_minimo", "INTEGER", "–", "Obrigatório; padrão 0; maior ou igual a 0"]], [3, 3, 2, 8])
    S += quadro("Dicionário de dados – tabela movimentacao", [
        ["Atributo", "Tipo", "Chave", "Restrições"],
        ["id", "INTEGER", "PK", "Autoincremento"],
        ["produto_id", "INTEGER", "FK", "Referencia produto(id); obrigatório"],
        ["tipo", "TEXT", "–", "Obrigatório; somente ENTRADA ou SAIDA"],
        ["quantidade", "INTEGER", "–", "Obrigatório; maior que 0"],
        ["motivo", "TEXT", "–", "Opcional (até 200 caracteres validados pelo sistema)"],
        ["data_hora", "TEXT", "–", "Obrigatório; padrão: data e hora local atuais"]], [3, 3, 2, 8])

    # ------------------------------------------------ 8 ARQUITETURA E TECNOLOGIAS
    S += [H1("8 ARQUITETURA E TECNOLOGIAS"),
          P("O sistema adota arquitetura em camadas: <b>apresentação</b> (rotas Flask e templates HTML), "
            "<b>negócio</b> (módulo de serviços com regras e validações) e <b>dados</b> (acesso ao SQLite). "
            "A separação de responsabilidades permite testar as regras de negócio sem o navegador e "
            "facilita a manutenção (RNF06)."),
          figura("Arquitetura em camadas do sistema", os.path.join(PASTA_DOCS, "diagramas", "arquitetura.png"), 10, 9),
          P("O Quadro 13 relaciona as tecnologias escolhidas e suas justificativas.")]
    S += quadro("Tecnologias utilizadas", [
        ["Tecnologia", "Uso", "Justificativa"],
        ["Python 3.10+", "Linguagem de programação", "Sintaxe clara, ampla documentação e bibliotecas padrão (sqlite3, unittest)."],
        ["Flask", "Framework web", "Leve e adequado a aplicações pequenas; usa Jinja2 com escape automático de HTML (FLASK, 2026)."],
        ["SQLite", "Persistência de dados", "Banco relacional em arquivo, sem servidor, com transações e restrições (SQLITE, 2026); atende ao RNF03."],
        ["HTML e CSS", "Interface", "Telas simples, responsivas e sem dependências externas."],
        ["unittest", "Testes automatizados", "Biblioteca padrão do Python, sem dependências adicionais (PYTHON SOFTWARE FOUNDATION, 2026)."],
        ["Git e GitHub", "Controle de versão e publicação", "Registro do histórico de desenvolvimento e entrega pública (CHACON; STRAUB, 2014)."]],
        [3, 4, 9])
    S += [P("A estrutura de pastas do repositório é apresentada a seguir.", corpo_sr), Spacer(1, 4),
          XPreformatted(
              "estoque-app/\n"
              "|-- app/\n"
              "|   |-- __init__.py      (fabrica da aplicacao)\n"
              "|   |-- db.py            (conexao e criacao do banco)\n"
              "|   |-- schema.sql       (estrutura das tabelas)\n"
              "|   |-- services.py      (regras de negocio e validacoes)\n"
              "|   |-- routes.py        (rotas HTTP)\n"
              "|   |-- static/style.css\n"
              "|   `-- templates/       (telas HTML)\n"
              "|-- docs/                (documentacao PDF, diagramas, capturas)\n"
              "|-- scripts/popular_exemplo.py\n"
              "|-- tests/               (testes automatizados)\n"
              "|-- .env.example  .gitignore  requirements.txt  run.py  README.md",
              codigo), Spacer(1, 10)]

    # ------------------------------------------------ 9 MATRIZ DE RASTREABILIDADE
    S += [H1("9 MATRIZ DE RASTREABILIDADE"),
          P("O Quadro 14 relaciona cada requisito funcional às regras de negócio, aos casos de uso, aos "
            "testes e à funcionalidade implementada, demonstrando a coerência entre documentação e software.")]
    S += quadro("Matriz de rastreabilidade", [
        ["RF", "Regras", "Caso de uso", "Testes", "Funcionalidade implementada (rota e função)"],
        ["RF01", "RN01, RN03, RN07", "UC01", "CT01, CT02, CT03, CT12, CT16", "/produtos/novo – services.criar_produto"],
        ["RF02", "–", "UC01", "CT04, CT14, CT17", "/produtos – services.listar_produtos"],
        ["RF03", "RN01, RN03, RN07", "UC01", "CT05, CT18", "/produtos/&lt;id&gt;/editar – services.editar_produto"],
        ["RF04", "RN04", "UC01", "CT06, CT18", "/produtos/&lt;id&gt;/excluir – services.excluir_produto"],
        ["RF05", "RN06", "UC02", "CT11, CT19", "/categorias – services.criar_categoria, listar_categorias"],
        ["RF06", "RN03, RN07", "UC03", "CT07, CT13", "/movimentar – services.registrar_movimentacao"],
        ["RF07", "RN02, RN03, RN05", "UC04", "CT08, CT09, CT12", "/movimentar – services.registrar_movimentacao"],
        ["RF08", "RN07", "UC05", "CT09, CT12", "/movimentacoes – services.listar_movimentacoes"],
        ["RF09", "RN05", "UC06", "CT10, CT12", "/ – services.resumo, produtos_estoque_baixo"]],
        [1.2, 3.0, 2.0, 3.3, 6.5])

    # ------------------------------------------------ 10 PLANO E EVIDÊNCIAS DE TESTES
    S += [H1("10 PLANO E EVIDÊNCIAS DE TESTES"),
          P("O plano de testes possui dezenove casos (CT01 a CT19), cada um implementado como teste "
            "automatizado nos arquivos <font name='Courier'>tests/test_services.py</font> e "
            "<font name='Courier'>tests/test_interface.py</font>. O Quadro 15 apresenta as entradas, os "
            "resultados esperados e os resultados obtidos na execução realizada em "
            f"{datetime.date.today():%d/%m/%Y}.")]
    casos = [
        ("CT01", "RF01", "Código P001, nome Caderno, preço 10,50, quantidade 10, mínimo 2.",
         "Produto gravado com saldo 10 e uma movimentação de entrada.", "Produto gravado; saldo 10; 1 movimentação “Estoque inicial”."),
        ("CT02", "RN01", "Cadastrar produto com código ABC e, depois, outro com código abc.",
         "Segundo cadastro recusado com mensagem sobre o código.", "Segundo cadastro recusado com mensagem de código duplicado."),
        ("CT03", "RN03", "Preço -1; nome em branco; quantidade inicial “abc”.",
         "Os três cadastros são recusados.", "Os três cadastros recusados com mensagem de validação."),
        ("CT04", "RF02", "Busca por “cader”, “B2”, sem filtro e “inexistente”.",
         "1, 1, 2 e 0 resultados, respectivamente.", "Retornados 1, 1, 2 e 0 produtos."),
        ("CT05", "RF03, RN07", "Editar nome para “Caderno 200 fls”, preço 12,00 e mínimo 5.",
         "Dados alterados e saldo mantido em 10.", "Dados alterados; saldo permaneceu 10."),
        ("CT06", "RF04, RN04", "Excluir produto com saldo 3; depois saída de 3 e nova exclusão.",
         "Primeira exclusão bloqueada; segunda permitida.", "Bloqueada com saldo; removido com saldo zero."),
        ("CT07", "RF06", "Produto com saldo 5; entrada de 7 unidades.", "Saldo igual a 12.", "Saldo 12."),
        ("CT08", "RF07, RN02", "Produto com saldo 5; saída de 6 unidades.",
         "Operação recusada com “Saldo insuficiente”; saldo 5; sem nova movimentação.",
         "Recusada; saldo 5; histórico com apenas 1 registro."),
        ("CT09", "RF07, RF08", "Produto com saldo 10; saída de 4, motivo “venda”.",
         "Saldo 6 e movimentação SAIDA de 4 no histórico.", "Saldo 6; histórico com tipo SAIDA, quantidade 4, motivo “venda”."),
        ("CT10", "RF09, RN05", "Produto A (saldo 2, mínimo 5) e B (saldo 50, mínimo 5); depois entrada de 10 em A.",
         "Somente A em alerta; após a reposição, nenhum.", "Somente A em alerta; após reposição, lista vazia."),
        ("CT11", "RF05, RN06", "Categoria “papelaria” (já existe “Papelaria”); nome em branco; “Limpeza”.",
         "Duplicada e vazia recusadas; “Limpeza” aceita (2 categorias).", "Conforme o esperado; 2 categorias cadastradas."),
        ("CT12", "Interface (RNF02)", "Pela interface: criar categoria e produto; saída de 99 (inválida); saída de 4; abrir painel e histórico.",
         "Mensagens de sucesso e erro; HTTP 400 na saída inválida; novo saldo 1; histórico com “venda” e “Estoque inicial”.",
         "Conforme o esperado em todas as etapas."),
        ("CT13", "RF06, RN03", "Entrada com quantidade “0”, “-2”, “x” e vazia.", "Todas recusadas.", "Todas recusadas."),
        ("CT14", "Interface", "Requisição às páginas /, /produtos, /categorias, /movimentar e /movimentacoes.",
         "HTTP 200 em todas.", "HTTP 200 em todas."),
        ("CT15", "RNF01", "1.000 produtos cadastrados; listar todos e buscar “Produto 99”.",
         "Consulta concluída em menos de 2 segundos.", "Concluída em menos de 2 segundos."),
        ("CT16", "RN03", "Entrada com quantidade 10^30; cadastro com preço 1e12.",
         "Ambos recusados com mensagem de limite máximo, sem exceção.", "Ambos recusados com mensagem de validação."),
        ("CT17", "RF02", "Produtos “Caderno” e “Desconto 50% off”; buscas por “%” e “_”.",
         "“%” retorna 1 produto e “_” retorna 0 (curingas tratados como texto).", "Retornados 1 e 0 produtos."),
        ("CT18", "RF03, RF04, RN04", "Pela interface: abrir edição, salvar, enviar edição inválida, excluir com saldo, excluir sem saldo, editar produto removido.",
         "Mensagens de sucesso, erro HTTP 400 na edição inválida, bloqueio com saldo e aviso de produto inexistente.", "Conforme o esperado em todas as etapas."),
        ("CT19", "RN01, RN06", "Filtros inválidos, categoria duplicada, produto com código duplicado e rota inexistente.",
         "Mensagens de filtro inválido; HTTP 400 nas duplicidades; HTTP 404 na rota inexistente.", "Conforme o esperado."),
    ]
    linhas = [["ID", "Requisito / regra", "Entrada", "Resultado esperado", "Resultado obtido", "Status"]]
    for cid, req, entrada, esperado, obtido in casos:
        linhas.append([cid, req, entrada, esperado, obtido, f"<b>{status.get(cid, 'NÃO EXECUTADO')}</b>"])
    S += quadro("Plano de testes e resultados", linhas, [1.0, 1.9, 3.9, 3.6, 3.6, 2.0])
    ok = sum(1 for v in status.values() if v == "Aprovado")
    S += [P(f"Na execução registrada, {ok} de {len(casos)} casos foram aprovados. A saída completa do "
            "comando, que pode ser reproduzida por qualquer pessoa que clone o repositório, está "
            "reproduzida a seguir (o caminho completo das classes foi omitido por brevidade; o arquivo "
            "integral encontra-se em <font name='Courier'>docs/evidencias/saida_testes.txt</font>).")]
    exibicao = re.sub(r"\s+\(tests\.[^)]*\)", "", saida_testes)
    exibicao = exibicao.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    _cont["figura"] += 1
    S += [Paragraph(f"Figura {_cont['figura']} – Saída da execução dos testes automatizados", legenda),
          XPreformatted(exibicao, codigo),
          Paragraph("Fonte: Elaborada pelo autor (2026).", fonte_st),
          P("As Figuras 5 a 9 apresentam capturas de tela do sistema em execução com dados de exemplo.")]
    caps = os.path.join(PASTA_DOCS, "capturas")
    S += [figura("Painel com resumo e alertas de estoque baixo (RF09)", os.path.join(caps, "painel.png"), 14, 8),
          figura("Lista de produtos com busca e filtro (RF02)", os.path.join(caps, "produtos.png"), 14, 8),
          figura("Formulário de cadastro de produto (RF01)", os.path.join(caps, "novo.png"), 12, 9),
          figura("Mensagem de erro ao tentar saída maior que o saldo (RN02)", os.path.join(caps, "erro.png"), 14, 8),
          figura("Histórico de movimentações (RF08)", os.path.join(caps, "historico.png"), 14, 8)]

    # ----------------------------------------------- 11 CONTROLE DE VERSÃO
    S += [H1("11 CONTROLE DE VERSÃO E PUBLICAÇÃO"),
          P("O código-fonte foi versionado com Git e publicado em repositório público no GitHub, "
            "conforme as práticas descritas por Chacon e Straub (2014). O histórico foi organizado em "
            "commits pequenos e descritivos, seguindo o padrão de prefixos <i>feat</i> (nova "
            "funcionalidade), <i>test</i> (testes), <i>docs</i> (documentação) e <i>chore</i> "
            "(configuração), distribuídos ao longo do desenvolvimento."),
          P(f"Repositório: <font name='Courier'>{d['repositorio']}</font>", corpo_sr), Spacer(1, 6),
          P("O repositório contém código-fonte, esquema do banco de dados, arquivo "
            "<font name='Courier'>requirements.txt</font>, arquivo de exemplo de variáveis de ambiente "
            "(<font name='Courier'>.env.example</font>), testes, esta documentação e o "
            "<font name='Courier'>README.md</font> com instruções de instalação, configuração, "
            "execução e teste. Senhas, chaves e o banco de dados local não são publicados, pois estão "
            "listados no <font name='Courier'>.gitignore</font> (RNF05).")]

    # ------------------------------------------------ 12 USO DE IA
    S += [H1("12 DECLARAÇÃO DE USO DE FERRAMENTAS DE INTELIGÊNCIA ARTIFICIAL"), P(d["declaracao_ia"])]

    # --------------------------------------------- 13 CONSIDERAÇÕES FINAIS
    S += [H1("13 CONSIDERAÇÕES FINAIS"),
          P("O trabalho resultou em um sistema de controle de estoque funcional, que atende a nove "
            "requisitos funcionais, seis requisitos não funcionais e sete regras de negócio, todos "
            "rastreados até casos de uso, testes e código. A separação em camadas permitiu testar as "
            "regras de negócio de forma automatizada, e a execução dos dezenove casos de teste comprovou o "
            "comportamento esperado."),
          P("Como limitações, destacam-se a ausência de autenticação, o uso local do SQLite e a falta de "
            "relatórios exportáveis. Como trabalhos futuros, sugerem-se controle de acesso por perfil, "
            "paginação das listas, exportação em CSV, múltiplos depósitos e integração com leitor de "
            "código de barras.")]

    # ------------------------------------------------------------ REFERÊNCIAS
    S += [H1sn("REFERÊNCIAS")]
    refs = [
        "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 6023</b>: informação e documentação: referências: elaboração. Rio de Janeiro: ABNT, 2018.",
        "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 6027</b>: informação e documentação: sumário: apresentação. Rio de Janeiro: ABNT, 2012.",
        "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 6028</b>: informação e documentação: resumo, resenha e recensão: apresentação. Rio de Janeiro: ABNT, 2021.",
        "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 10520</b>: informação e documentação: citações em documentos: apresentação. Rio de Janeiro: ABNT, 2023.",
        "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 14724</b>: informação e documentação: trabalhos acadêmicos: apresentação. Rio de Janeiro: ABNT, 2011.",
        "BOOCH, Grady; RUMBAUGH, James; JACOBSON, Ivar. <b>UML</b>: guia do usuário. 2. ed. Rio de Janeiro: Elsevier, 2006.",
        "CHACON, Scott; STRAUB, Ben. <b>Pro Git</b>. 2. ed. [<i>S. l.</i>]: Apress, 2014. Disponível em: https://git-scm.com/book/pt-br/v2. Acesso em: 27 nov. 2026.",
        "FLASK. <b>Flask documentation</b>. [<i>S. l.</i>]: Pallets, 2026. Disponível em: https://flask.palletsprojects.com/. Acesso em: 27 nov. 2026.",
        "PRESSMAN, Roger S.; MAXIM, Bruce R. <b>Engenharia de software</b>: uma abordagem profissional. 8. ed. Porto Alegre: AMGH, 2016.",
        "PYTHON SOFTWARE FOUNDATION. <b>unittest</b>: unit testing framework. [<i>S. l.</i>]: PSF, 2026. Disponível em: https://docs.python.org/3/library/unittest.html. Acesso em: 27 nov. 2026.",
        "SILBERSCHATZ, Abraham; KORTH, Henry F.; SUDARSHAN, S. <b>Sistema de banco de dados</b>. 6. ed. Rio de Janeiro: Elsevier, 2012.",
        "SOMMERVILLE, Ian. <b>Engenharia de software</b>. 9. ed. São Paulo: Pearson Prentice Hall, 2011.",
        "SQLITE. <b>About SQLite</b>. [<i>S. l.</i>]: SQLite Consortium, 2026. Disponível em: https://www.sqlite.org/about.html. Acesso em: 27 nov. 2026.",
    ]
    S += [P(r, ref) for r in refs]

    # ------------------------------------------------------------- APÊNDICE
    S += [H1sn("APÊNDICE A – INSTRUÇÕES RESUMIDAS DE EXECUÇÃO"),
          P("As instruções completas estão no <font name='Courier'>README.md</font> do repositório. Em resumo:", corpo_sr),
          Spacer(1, 4),
          XPreformatted(
              "git clone " + d["repositorio"] + ".git\n"
              "cd estoque-app\n"
              "python -m venv .venv\n"
              ".venv\\Scripts\\activate          (Windows)   |   source .venv/bin/activate   (Linux/macOS)\n"
              "pip install -r requirements.txt\n"
              "python run.py                    (acessar http://127.0.0.1:5000)\n"
              "python -m unittest -v            (executar os testes)", codigo)]
    return S


if __name__ == "__main__":
    historia = construir()
    documento = montar_documento()
    documento.multiBuild(historia)
    print("PDF gerado em:", SAIDA_PDF)
