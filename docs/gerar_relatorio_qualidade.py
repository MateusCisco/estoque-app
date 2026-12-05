"""Gera o relatório de Qualidade de Software (PDF, ABNT) a partir do Sistema de Controle de Estoque.

Uso (a partir da raiz do projeto):
    pip install reportlab matplotlib pillow
    python docs/gerar_relatorio_qualidade.py

Reaproveita os estilos de gerar_documentacao.py (edite o dicionário DADOS lá).
O script executa os testes, os testes exploratórios e as medições de métricas e usa
os resultados reais no relatório.
"""
import datetime
import json
import os
import platform
import re
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gerar_documentacao as gd  # noqa: E402
from gerar_documentacao import (H1, H1sn, H2, P, Paragraph, PageBreak, NextPageTemplate, Spacer,  # noqa: E402
                                TableOfContents, ParagraphStyle, XPreformatted, alineas, centro,
                                centro_b, codigo, corpo_sr, figura, fonte_st, legenda, natureza,
                                quadro, titulo_central, FONTE, FONTE_B, cm)

RAIZ = gd.RAIZ
PASTA_DOCS = gd.PASTA_DOCS
SAIDA = os.path.join(PASTA_DOCS, "Relatorio_Qualidade_de_Software.pdf")


def executar_json(script):
    proc = subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", script)], cwd=RAIZ,
                          capture_output=True, text=True)
    return json.loads(proc.stdout)


def nq():
    """Número que o próximo quadro receberá."""
    return gd._cont["quadro"] + 1


def nf():
    """Número que a próxima figura receberá."""
    return gd._cont["figura"] + 1


def pct(a, b):
    return f"{100 * a / b:.0f}%"


def construir():
    gd._cont.update(quadro=0, figura=0)
    saida_testes, status = gd.executar_testes()
    expl = executar_json("testes_exploratorios.py")
    met = executar_json("medir_metricas.py")
    with open(os.path.join(gd.EVID, "exploratorios_e_desempenho.json"), "w", encoding="utf-8") as f:
        json.dump(expl, f, ensure_ascii=False, indent=2)
    with open(os.path.join(gd.EVID, "metricas_codigo.json"), "w", encoding="utf-8") as f:
        json.dump(met, f, ensure_ascii=False, indent=2)
    desemp = expl["desempenho"]
    te = expl["exploratorios"]
    te_ok = sum(1 for t in te if t["ok"])
    ct_ok = sum(1 for v in status.values() if v == "Aprovado")
    ct_total = len(status)
    try:
        from importlib.metadata import version
        versao_flask = version("flask")
    except Exception:  # noqa: BLE001
        versao_flask = "3.x"
    d = gd.DADOS
    data_hoje = f"{datetime.date.today():%d/%m/%Y}"
    S = []

    # ------------------------------------------------------------ capa e rosto
    S += [P(d["instituicao"].upper(), centro_b), Spacer(1, 0.6 * cm), P(d["curso"].upper(), centro),
          Spacer(1, 4.5 * cm), P(d["aluno"].upper(), centro_b), Spacer(1, 4.5 * cm),
          P("RELATÓRIO DE QUALIDADE DE SOFTWARE", centro_b),
          P("planejamento, verificação e avaliação do Sistema de Controle de Estoque", centro),
          Spacer(1, 5.2 * cm), P(d["cidade"], centro), P(d["ano"], centro),
          NextPageTemplate("sem_numero"), PageBreak()]
    S += [P(d["aluno"].upper(), centro_b), Spacer(1, 5 * cm), P("RELATÓRIO DE QUALIDADE DE SOFTWARE", centro_b),
          P("planejamento, verificação e avaliação do Sistema de Controle de Estoque", centro),
          Spacer(1, 2.5 * cm),
          P(f"Relatório do Regime de Acompanhamento da disciplina de Qualidade de Software, do curso de "
            f"{d['curso']}, da {d['instituicao']}.", natureza),
          Spacer(1, 0.5 * cm), P(f"Professor(a): {d['professor']}", natureza), Spacer(1, 5.5 * cm),
          P(d["cidade"], centro), P(d["ano"], centro), PageBreak()]

    # ------------------------------------------------------------------ resumo
    S += [P("RESUMO", titulo_central),
          P("Este relatório aplica conceitos, normas e práticas de qualidade de software ao planejamento, "
            "desenvolvimento, verificação e avaliação de um sistema web de controle de estoque. A "
            "fundamentação teórica conceitua qualidade de software, compara as normas ISO 9000, ISO/IEC "
            "15504 (SPICE), ISO/IEC 12207, CMMI e MPS.BR e descreve os modelos de qualidade de produto "
            "ISO/IEC 9126, ISO/IEC 25010 e ISO 9241. Com base nesses referenciais, foi elaborado um Plano "
            "de Garantia da Qualidade de Software (PGQS) com métricas para seis características de "
            "qualidade, critérios de aceitação, padrões de código e documentação, atividades de "
            f"verificação e validação e estratégias de gestão da configuração e de controle de mudanças. "
            f"Na aplicação prática, {ct_total} casos de teste automatizados, {len(te)} testes exploratórios "
            "de robustez e segurança, medições de desempenho, uma avaliação heurística de usabilidade e "
            "medições de manutenibilidade foram executados. Os testes revelaram três defeitos, todos "
            "corrigidos e cobertos por testes de regressão, e as métricas foram comparadas às metas do PGQS.",
            corpo_sr), Spacer(1, 0.6 * cm),
          P("<b>Palavras-chave:</b> qualidade de software; plano de garantia da qualidade; testes; ISO/IEC "
            "25010; métricas.", corpo_sr), PageBreak()]

    toc = TableOfContents()
    toc.dotsMinLevel = 0
    toc.levelStyles = [
        ParagraphStyle("t0", fontName=FONTE_B, fontSize=10.5, leading=11.5, leftIndent=0, rightIndent=0.8 * cm,
                       firstLineIndent=0, spaceBefore=1, spaceAfter=0),
        ParagraphStyle("t1", fontName=FONTE, fontSize=10.5, leading=11.5, spaceBefore=0, spaceAfter=0, leftIndent=0.8 * cm,
                       rightIndent=0.8 * cm, firstLineIndent=0)]
    S += [P("SUMÁRIO", titulo_central), toc, NextPageTemplate("com_numero"), PageBreak()]

    # ===================================================== 1 INTRODUÇÃO E OBJETIVOS
    S += [H1("1 INTRODUÇÃO E OBJETIVOS"), H2("1.1 Contexto"),
          P("A qualidade não pode ser acrescentada ao software no final do desenvolvimento: ela precisa ser "
            "planejada, medida e verificada ao longo de todo o ciclo de vida (PRESSMAN; MAXIM, 2016). "
            "Falhas encontradas tardiamente custam mais para corrigir e afetam a confiança do usuário. "
            "Por isso, normas e modelos como a ISO/IEC 25010 e o CMMI organizam práticas de "
            "garantia e controle da qualidade."),
          P("Este relatório documenta o Regime de Acompanhamento da disciplina de Qualidade de Software. "
            "Como objeto de estudo, foi utilizado o <b>Sistema de Controle de Estoque</b>, um sistema web "
            "pequeno, desenvolvido em Python, Flask e SQLite, cujos requisitos, regras de negócio e "
            "arquitetura já haviam sido especificados em documentação técnica anterior. Reaproveitar esse "
            "sistema permitiu concentrar o trabalho no que é próprio da qualidade: definir métricas, "
            "planejar a verificação, testar, registrar defeitos e analisar resultados."),
          H2("1.2 Objetivos"),
          P("<b>Objetivo geral:</b> aplicar conceitos, normas e práticas de qualidade de software no "
            "planejamento, desenvolvimento, verificação e avaliação do Sistema de Controle de Estoque.",
            corpo_sr), P("<b>Objetivos específicos:</b>", corpo_sr)]
    S += alineas([
        "conceituar qualidade de software e comparar as normas ISO 9000, 15504, 12207, CMMI e MPS.BR",
        "descrever os modelos de qualidade de produto ISO/IEC 25010, ISO/IEC 9126 e ISO 9241",
        "elaborar o Plano de Garantia da Qualidade de Software (PGQS) do sistema",
        "executar testes funcionais e não funcionais baseados nos requisitos",
        "registrar os defeitos encontrados e analisar os resultados frente às métricas definidas",
    ])
    S += [H2("1.3 Organização do relatório"),
          P("A seção 2 apresenta a fundamentação teórica; a seção 3 descreve o sistema; a seção 4 "
            "apresenta o PGQS; a seção 5 relata a aplicação prática e os resultados; e a seção 6 traz as "
            "considerações finais. O formato segue a ABNT NBR 14724 (ASSOCIAÇÃO BRASILEIRA DE NORMAS "
            "TÉCNICAS, 2011).")]

    # ===================================================== 2 FUNDAMENTAÇÃO TEÓRICA
    S += [H1("2 FUNDAMENTAÇÃO TEÓRICA"), H2("2.1 Qualidade de software e sua importância no ciclo de vida"),
          P("Para Pressman e Maxim (2016), qualidade de software é a conformidade com os requisitos "
            "funcionais e de desempenho declarados, com os padrões de desenvolvimento documentados e com "
            "as características implícitas esperadas de qualquer software profissional. Sommerville (2011) "
            "acrescenta que a qualidade deve ser tratada tanto no <i>produto</i> quanto no <i>processo</i>: "
            "um processo bem definido aumenta a chance de se obter um produto de boa qualidade. A "
            "ISO/IEC 25010 define qualidade do produto como o grau em que ele satisfaz as necessidades "
            "declaradas e implícitas dos usuários quando usado em condições especificadas (INTERNATIONAL "
            "ORGANIZATION FOR STANDARDIZATION, 2011)."),
          P("A importância da qualidade se manifesta em todas as fases do ciclo de vida:")]
    S += alineas([
        "<b>requisitos:</b> requisitos claros, completos e verificáveis são a base para qualquer teste",
        "<b>projeto:</b> decisões de arquitetura determinam a manutenibilidade, o desempenho e a segurança",
        "<b>implementação:</b> padrões de código e revisões reduzem defeitos e facilitam a leitura",
        "<b>verificação e validação:</b> testes e inspeções detectam falhas antes da entrega",
        "<b>operação e manutenção:</b> a manutenção concentra grande parte do custo total do software, "
        "e códigos de baixa qualidade tornam cada alteração mais cara e arriscada",
    ])
    S += [P("É útil distinguir três conceitos. A <b>garantia da qualidade</b> atua no processo, de forma "
            "preventiva, definindo padrões, métricas e atividades; o <b>controle da qualidade</b> atua no "
            "produto, de forma detectiva, por meio de revisões e testes. Já a <b>verificação</b> responde "
            "se o produto está sendo construído corretamente (conforme a especificação), enquanto a "
            "<b>validação</b> responde se o produto correto está sendo construído (se atende à necessidade "
            "do usuário) (SOMMERVILLE, 2011)."),
          H2("2.2 Normas e modelos de processo"),
          P("<b>ISO 9000.</b> A família ISO 9000 trata de sistemas de gestão da qualidade. A ISO 9000 "
            "apresenta fundamentos e vocabulário, e a ISO 9001 estabelece requisitos que permitem a uma "
            "organização obter certificação. É genérica, aplicável a qualquer tipo de organização, e "
            "baseia-se em princípios como foco no cliente, abordagem de processos e melhoria contínua. "
            "Para software, a ISO/IEC/IEEE 90003 orienta a aplicação da ISO 9001."),
          P("<b>ISO/IEC 15504 (SPICE).</b> Estabelece um processo e uma escala para avaliar a capacidade dos "
            "processos de uma organização, com níveis de 0 (incompleto) a 5 (em otimização). Cada processo "
            "é avaliado individualmente. Foi substituída pela série ISO/IEC 33000, que mantém a lógica de "
            "avaliação de capacidade."),
          P("<b>ISO/IEC 12207.</b> Define os processos do ciclo de vida do software, como aquisição, "
            "fornecimento, desenvolvimento, operação, manutenção e processos de apoio (garantia da "
            "qualidade, verificação, validação, gestão da configuração, entre outros). Descreve <i>quais</i> "
            "processos e atividades devem existir, mas não mede a maturidade da organização. Sua versão "
            "atual é a ISO/IEC/IEEE 12207:2017."),
          P("<b>CMMI.</b> O <i>Capability Maturity Model Integration</i> foi criado pelo Software "
            "Engineering Institute (Carnegie Mellon) e reúne boas práticas organizadas em áreas de "
            "processo. Na versão 1.3, a representação por estágios classifica a organização em cinco níveis "
            "de maturidade: inicial, gerenciado, definido, gerenciado quantitativamente e em otimização. "
            "A versão 2.0 reestruturou o modelo e é mantida atualmente pela ISACA."),
          P("<b>MPS.BR.</b> O programa Melhoria de Processo do Software Brasileiro, coordenado pela Softex, "
            "propõe um modelo de referência (MR-MPS-SW) com sete níveis, de G (parcialmente gerenciado) a A "
            "(em otimização). É baseado nas normas ISO/IEC 12207 e 15504 e compatível com o CMMI, mas "
            "foi concebido para a realidade de micro, pequenas e médias empresas brasileiras, com custo "
            "de avaliação menor e evolução gradual (SOFTEX, 2021)."),
          P(f"O Quadro {nq()} compara os cinco referenciais.")]
    S += quadro("Comparação entre ISO 9000, ISO/IEC 15504, ISO/IEC 12207, CMMI e MPS.BR", [
        ["Referencial", "Foco principal", "Escopo", "Estrutura / níveis", "Uso típico"],
        ["ISO 9000 / 9001", "Sistema de gestão da qualidade", "Qualquer organização (não é específica de software)",
         "Requisitos; certificação (conforme ou não conforme)", "Certificação de qualidade organizacional"],
        ["ISO/IEC 15504 (SPICE)", "Avaliação da capacidade de processos", "Processos de software (e sistemas)",
         "Níveis de capacidade de 0 a 5, por processo", "Avaliação e melhoria de processos"],
        ["ISO/IEC 12207", "Processos do ciclo de vida do software", "Software",
         "Catálogo de processos e atividades; sem níveis", "Definir os processos que a organização deve ter"],
        ["CMMI", "Maturidade e capacidade de processos", "Desenvolvimento, serviços e aquisição",
         "Áreas de processo; maturidade de 1 a 5 (v1.3)", "Avaliação reconhecida internacionalmente"],
        ["MPS.BR", "Melhoria de processo do software brasileiro", "Software e serviços (empresas brasileiras)",
         "Sete níveis, de G a A", "Pequenas e médias empresas; custo reduzido"]],
        [2.4, 3.3, 3.4, 3.7, 3.2], fonte_txt="Elaborado pelo autor, com base em Pressman e Maxim (2016) e Sommerville (2011).")
    S += [P("<b>Semelhanças.</b> Os referenciais têm em comum:", corpo_sr)]
    S += alineas([
        "o objetivo de melhorar a qualidade por meio do controle dos processos, e não apenas do produto final",
        "a lógica de melhoria contínua e a exigência de processos definidos e documentados",
        "o uso de avaliações ou auditorias para verificar a aderência (com exceção da ISO/IEC 12207, que apenas define processos)",
        "a relação entre si: o MPS.BR se baseia nas ISO/IEC 12207 e 15504 e é compatível com o CMMI",
    ])
    S += [P("<b>Diferenças.</b> As principais são:", corpo_sr)]
    S += alineas([
        "<b>abrangência:</b> a ISO 9000 é genérica; as demais são específicas para software",
        "<b>natureza:</b> a ISO/IEC 12207 define <i>quais</i> processos existem; a ISO/IEC 15504, o CMMI e o "
        "MPS.BR avaliam <i>quão bem</i> eles são executados",
        "<b>escala:</b> a ISO/IEC 15504 mede a capacidade de cada processo (0 a 5); o CMMI e o MPS.BR "
        "classificam a organização em níveis (5 e 7 níveis, respectivamente); a ISO 9001 apenas certifica a conformidade",
        "<b>público e custo:</b> o MPS.BR foi pensado para empresas brasileiras de menor porte, enquanto o "
        "CMMI tem reconhecimento global e custo mais elevado",
    ])
    S += [H2("2.3 Modelos de qualidade de produto"),
          P("<b>ISO/IEC 9126.</b> Publicada em 2001, organiza a qualidade do produto de software em seis "
            "características, subdivididas em subcaracterísticas. Foi substituída pela ISO/IEC 25010 "
            f"dentro da série SQuaRE (ISO/IEC 25000). O Quadro {nq()} relaciona as duas.")]
    S += quadro("Características da ISO/IEC 9126 e correspondência com a ISO/IEC 25010", [
        ["Característica (9126)", "Subcaracterísticas (9126)", "Na ISO/IEC 25010"],
        ["Funcionalidade", "Adequação, acurácia, interoperabilidade, segurança de acesso, conformidade",
         "Adequação funcional (completude, correção, pertinência); segurança e interoperabilidade foram separadas"],
        ["Confiabilidade", "Maturidade, tolerância a falhas, recuperabilidade", "Confiabilidade (inclui disponibilidade)"],
        ["Usabilidade", "Inteligibilidade, apreensibilidade, operacionalidade, atratividade",
         "Usabilidade (reconhecibilidade de adequação, aprendizagem, operabilidade, proteção contra erros do "
         "usuário, estética da interface, acessibilidade)"],
        ["Eficiência", "Comportamento em relação ao tempo, utilização de recursos",
         "Eficiência de desempenho (comportamento temporal, utilização de recursos, capacidade)"],
        ["Manutenibilidade", "Analisabilidade, modificabilidade, estabilidade, testabilidade",
         "Manutenibilidade (modularidade, reusabilidade, analisabilidade, modificabilidade, testabilidade)"],
        ["Portabilidade", "Adaptabilidade, capacidade de ser instalado, coexistência, capacidade de substituir",
         "Portabilidade (adaptabilidade, instalabilidade, substituibilidade)"],
        ["(nova)", "–", "Segurança (confidencialidade, integridade, não repúdio, responsabilização, autenticidade)"],
        ["(nova)", "–", "Compatibilidade (coexistência, interoperabilidade)"]],
        [3.0, 5.4, 7.6], fonte_txt="Elaborado pelo autor, com base nas normas ISO/IEC 9126 e ISO/IEC 25010.")
    S += [P("<b>ISO/IEC 25010.</b> Define dois modelos: o de <i>qualidade do produto</i>, com oito "
            "características (adequação funcional, eficiência de desempenho, compatibilidade, "
            "usabilidade, confiabilidade, segurança, manutenibilidade e portabilidade), e o de "
            "<i>qualidade em uso</i>, com cinco (eficácia, eficiência, satisfação, ausência de riscos e "
            "cobertura de contexto). Neste trabalho, as seis características da ISO/IEC 9126 são "
            "usadas para organizar as métricas do PGQS, conforme pede o roteiro, e a segurança, "
            "característica incluída pela ISO/IEC 25010, é tratada nos testes exploratórios."),
          P("<b>ISO 9241.</b> Série sobre ergonomia da interação humano-sistema. A parte 11 define "
            "usabilidade como a medida em que um produto pode ser usado por usuários específicos para "
            "atingir objetivos com <b>eficácia</b>, <b>eficiência</b> e <b>satisfação</b> em um contexto de "
            "uso. A parte 110 estabelece sete princípios de diálogo: adequação à tarefa, autodescrição, "
            "controlabilidade, conformidade com as expectativas do usuário, tolerância a erros, adequação à "
            "individualização e adequação ao aprendizado. Esses princípios, junto às heurísticas de "
            "Nielsen (1993), orientam a avaliação de usabilidade da seção 5.")]

    # ===================================================== 3 DESCRIÇÃO DO SISTEMA
    S += [H1("3 DESCRIÇÃO DO SISTEMA DESENVOLVIDO"), H2("3.1 Escopo"),
          P("O Sistema de Controle de Estoque é uma aplicação web, executada localmente, destinada a "
            "pequenos comércios e almoxarifados. Permite cadastrar categorias e produtos, registrar entradas "
            "e saídas de mercadorias, consultar o histórico de movimentações e acompanhar, em um painel, "
            "os itens com estoque igual ou abaixo do mínimo. Os atores são o <b>Operador de Estoque</b> e o "
            "<b>Gestor</b>. Ficam fora do escopo: autenticação de usuários, múltiplos depósitos, controle "
            "por lote ou validade, integração fiscal e exportação de relatórios."),
          H2("3.2 Requisitos"),
          P(f"O Quadro {nq()} apresenta os requisitos funcionais, o Quadro {nq() + 1} os não funcionais e "
            f"o Quadro {nq() + 2} as regras de negócio. A especificação detalhada, com critérios de "
            "aceitação, está na documentação técnica do projeto.")]
    S += quadro("Requisitos funcionais", [
        ["ID", "Requisito", "Prioridade"],
        ["RF01", "Cadastrar produto (código, nome, categoria, preço, estoque mínimo e quantidade inicial)", "Alta"],
        ["RF02", "Consultar produtos com busca por nome ou código e filtro por categoria", "Alta"],
        ["RF03", "Editar dados do produto", "Média"],
        ["RF04", "Excluir produto, com confirmação", "Média"],
        ["RF05", "Cadastrar e listar categorias", "Alta"],
        ["RF06", "Registrar entrada de estoque", "Alta"],
        ["RF07", "Registrar saída de estoque", "Alta"],
        ["RF08", "Consultar histórico de movimentações, com filtro por produto", "Média"],
        ["RF09", "Exibir painel com resumo e alertas de estoque baixo", "Média"]], [1.5, 12.0, 2.5])
    S += quadro("Requisitos não funcionais", [
        ["ID", "Requisito", "Critério verificável"],
        ["RNF01", "Desempenho", "Listagem e busca com 1.000 produtos em até 2 segundos"],
        ["RNF02", "Usabilidade", "Funcionalidades a até 2 cliques do menu; toda ação exibe mensagem de sucesso ou erro"],
        ["RNF03", "Portabilidade", "Execução em Windows, Linux e macOS com Python 3.10+, sem servidor de banco de dados"],
        ["RNF04", "Integridade", "Saldo e histórico alterados na mesma transação; saldo nunca negativo"],
        ["RNF05", "Segurança", "Consultas parametrizadas, escape de HTML e nenhum segredo no repositório"],
        ["RNF06", "Manutenibilidade", "Código em camadas e ao menos 12 testes automatizados aprovados"]], [1.5, 3.0, 11.5])
    S += quadro("Regras de negócio", [
        ["ID", "Regra"],
        ["RN01", "O código do produto é único (sem diferenciar maiúsculas)"],
        ["RN02", "Não é permitida saída maior que o saldo"],
        ["RN03", "Preço, estoque mínimo e quantidades devem ser válidos (inteiros e não negativos; movimentação maior ou igual a 1)"],
        ["RN04", "Produto só pode ser excluído com saldo zero"],
        ["RN05", "Produto com saldo menor ou igual ao estoque mínimo entra em alerta"],
        ["RN06", "O nome da categoria é obrigatório e único"],
        ["RN07", "O saldo só é alterado por movimentação"]], [1.5, 14.5])
    S += [H2("3.3 Arquitetura geral"),
          P(f"O sistema adota arquitetura em três camadas, representada na Figura {nf()}: apresentação "
            "(rotas Flask e templates HTML), negócio (módulo de serviços com as regras e validações) e "
            "dados (acesso ao SQLite). A persistência usa três tabelas relacionadas: categoria, produto e "
            "movimentação. A separação em camadas permite testar as regras sem o navegador, o que "
            "favorece a testabilidade e a manutenibilidade."),
          figura("Arquitetura em camadas do sistema", os.path.join(PASTA_DOCS, "diagramas", "arquitetura.png"), 9, 8),
          P(f"A Figura {nf()} mostra o modelo entidade-relacionamento."),
          figura("Modelo entidade-relacionamento", os.path.join(PASTA_DOCS, "diagramas", "modelo_er.png"), 16, 7),
          P(f"As tecnologias utilizadas são Python 3.12, Flask {versao_flask}, SQLite {sqlite3.sqlite_version}, "
            "HTML e CSS, e o módulo <font name='Courier'>unittest</font> para os testes automatizados "
            "(FLASK, 2026; SQLITE, 2026; PYTHON SOFTWARE FOUNDATION, 2026).")]

    # ===================================================== 4 PGQS
    S += [H1("4 PLANO DE GARANTIA DA QUALIDADE DE SOFTWARE (PGQS)"), H2("4.1 Objetivo e escopo"),
          P("O PGQS define como a qualidade do Sistema de Controle de Estoque é planejada, medida, "
            "verificada e controlada. Aplica-se à versão 1.0 do sistema e a seus artefatos: requisitos, "
            "código-fonte, banco de dados, testes e documentação. Segue as boas práticas de garantia da "
            "qualidade descritas por Pressman e Maxim (2016) e Sommerville (2011) e adota a ISO/IEC 9126 "
            "como estrutura para as métricas."),
          H2("4.2 Papéis e responsabilidades"),
          P("Por se tratar de um trabalho individual, o autor acumula os papéis de desenvolvedor, "
            "responsável pela qualidade (planejamento e execução de testes e revisões) e gerente de "
            "configuração. O professor atua como cliente e validador final. Para reduzir o viés de "
            "quem testa o próprio código, os casos de teste foram derivados dos requisitos "
            "documentados e não da implementação."),
          H2("4.3 Métricas de qualidade"),
          P(f"O Quadro {nq()} define as métricas por característica de qualidade, com fórmula, meta e "
            "forma de coleta. As metas derivam dos requisitos não funcionais do sistema e de valores de "
            "referência usuais para um projeto pequeno.")]
    S += quadro("Métricas de qualidade do PGQS", [
        ["Cód.", "Característica", "Métrica e fórmula", "Meta", "Coleta"],
        ["M01", "Funcionalidade", "Completude funcional = RF implementados e aprovados / RF especificados", "100%", "Matriz de rastreabilidade e testes"],
        ["M02", "Funcionalidade", "Aprovação nos testes funcionais = casos aprovados / casos executados", "100%", "Execução do unittest"],
        ["M03", "Confiabilidade", "Defeitos críticos ou altos abertos na entrega", "0", "Registro de defeitos"],
        ["M04", "Confiabilidade", "Tolerância a falhas = entradas inválidas tratadas sem exceção / entradas inválidas testadas", "100%", "Testes exploratórios (TE01 a TE11)"],
        ["M05", "Usabilidade", "Máximo de cliques de navegação e confirmação por tarefa principal", "3 ou menos", "Análise das tarefas"],
        ["M06", "Usabilidade", "Heurísticas de Nielsen plenamente atendidas", "8 de 10 ou mais", "Avaliação heurística"],
        ["M07", "Eficiência", "Tempo de listagem e busca com 1.000 produtos (RNF01)", "2 s ou menos", "Medição por script"],
        ["M08", "Eficiência", "Tempo médio de resposta HTTP da listagem com 1.000 produtos", "500 ms ou menos", "Medição por script"],
        ["M09", "Manutenibilidade", "Complexidade ciclomática por função (média e máxima)", "média 5 ou menos; máx. 10", "Análise estática (ast)"],
        ["M10", "Manutenibilidade", "Cobertura de linhas dos testes automatizados", "80% ou mais", "Módulo trace"],
        ["M11", "Manutenibilidade", "Linhas acima de 100 colunas", "0", "Análise estática"],
        ["M12", "Manutenibilidade", "Regras de negócio identificáveis no código (comentário RNxx)", "7 de 7", "Inspeção"],
        ["M13", "Portabilidade", "Dependências externas de execução", "2 ou menos", "requirements.txt"],
        ["M14", "Portabilidade", "Sistemas operacionais com execução verificada", "2 ou mais", "Execução do README"]],
        [1.1, 2.9, 6.0, 2.6, 3.4])
    S += [H2("4.4 Critérios de aceitação"),
          P(f"A versão 1.0 só é considerada aceita se todos os critérios do Quadro {nq()} forem cumpridos.")]
    S += quadro("Critérios de aceitação da versão 1.0", [
        ["ID", "Critério", "Métrica relacionada"],
        ["CA01", "Todos os requisitos funcionais essenciais (prioridade alta) implementados e aprovados nos testes", "M01, M02"],
        ["CA02", "Nenhum defeito de severidade crítica ou alta em aberto", "M03"],
        ["CA03", "Todas as regras de negócio RN01 a RN07 aplicadas e verificadas por teste", "M02, M12"],
        ["CA04", "Entradas inválidas não geram falha não tratada (erro HTTP 500)", "M04"],
        ["CA05", "Requisitos não funcionais RNF01 a RNF06 verificados com evidência", "M05 a M14"],
        ["CA06", "Documentação consistente com a versão entregue (matriz de rastreabilidade atualizada)", "M01"],
        ["CA07", "Repositório com README, histórico de commits e nenhum segredo publicado", "M13, M14"]], [1.3, 11.7, 3.0])
    S += [H2("4.5 Padrões de documentação e de código"),
          P(f"O Quadro {nq()} reúne os padrões adotados. Eles são verificados nas revisões de código e, "
            "quando possível, por medição automática.")]
    S += quadro("Padrões de documentação e de código", [
        ["Área", "Padrão adotado", "Verificação"],
        ["Código", "Estilo da PEP 8 adaptado: nomes em snake_case, linhas de até 100 colunas, uma responsabilidade por função", "M09, M11 e revisão"],
        ["Organização", "Separação em camadas: rotas (routes.py), regras (services.py) e dados (db.py, schema.sql)", "Inspeção de arquitetura"],
        ["Regras de negócio", "Cada regra identificada no código por comentário RNxx", "M12"],
        ["Mensagens", "Mensagens ao usuário em português, objetivas, informando o motivo do erro", "Testes CT e TE"],
        ["Testes", "Um caso de teste por requisito ou regra, nomeado ctNN, com entrada, resultado esperado e obtido", "Plano de testes"],
        ["Documentação", "Documento em PDF conforme a ABNT NBR 14724, com requisitos identificados (RF, RNF, RN)", "Revisão"],
        ["Versionamento", "Commits pequenos com prefixos feat, fix, test, docs e chore", "Histórico do Git"],
        ["Defeitos", "Registro com identificador, descrição, severidade, causa, correção e teste de regressão", "Quadro de defeitos"]],
        [2.6, 9.6, 3.8])
    S += [H2("4.6 Verificação e validação"),
          P("A verificação confere se o sistema foi construído conforme a especificação; a validação "
            "confere se atende à necessidade do cliente (SOMMERVILLE, 2011). O Quadro "
            f"{nq()} lista as atividades planejadas, e o Quadro {nq() + 1} define a severidade dos defeitos.")]
    S += quadro("Atividades de verificação e validação", [
        ["Atividade", "Tipo", "Técnica", "Momento", "Artefato avaliado"],
        ["Inspeção de requisitos", "Verificação", "Revisão com lista de verificação (clareza, testabilidade, rastreabilidade)", "Antes da implementação", "Requisitos e regras"],
        ["Revisão de código", "Verificação", "Inspeção por lista de verificação e análise estática", "Após cada módulo", "Código-fonte"],
        ["Testes unitários e de integração", "Verificação", "Caixa-preta: partição de equivalência e valor-limite", "A cada alteração", "Serviços e rotas"],
        ["Testes exploratórios", "Verificação", "Entradas inesperadas, maliciosas e extremas", "Antes da entrega", "Sistema completo"],
        ["Testes de desempenho", "Verificação", "Medição de tempo com 1.000 produtos", "Antes da entrega", "Consultas e rotas"],
        ["Avaliação de usabilidade", "Validação", "Avaliação heurística e análise de tarefas", "Antes da entrega", "Interface"],
        ["Demonstração ao cliente", "Validação", "Execução dos fluxos principais", "Apresentação final", "Sistema completo"]],
        [3.2, 2.0, 5.2, 2.8, 2.8])
    S += quadro("Classificação de severidade de defeitos", [
        ["Severidade", "Definição", "Tratamento"],
        ["Crítica", "Perda de dados ou saldo incorreto", "Corrigir imediatamente; bloqueia a entrega"],
        ["Alta", "Impede uma funcionalidade ou gera falha não tratada", "Corrigir antes da entrega"],
        ["Média", "Comportamento incorreto com alternativa de uso", "Corrigir se houver tempo; registrar"],
        ["Baixa", "Problema cosmético ou de conveniência", "Registrar e planejar"]], [2.6, 7.0, 6.4])
    S += [H2("4.7 Gestão da configuração e controle de mudanças"),
          P("Os itens de configuração são controlados com Git e hospedados em repositório do GitHub. "
            f"O Quadro {nq()} lista esses itens, e o Quadro {nq() + 1} descreve o fluxo de mudanças.")]
    S += quadro("Itens de configuração", [
        ["Item", "Localização", "Controle"],
        ["Código-fonte", "app/", "Git; commits com prefixos padronizados"],
        ["Esquema do banco", "app/schema.sql", "Git; alterações com análise de impacto"],
        ["Testes automatizados", "tests/ e scripts/", "Git; executados a cada mudança"],
        ["Documentação e diagramas", "docs/", "Git; PDFs gerados por script a partir das fontes"],
        ["Configuração", "requirements.txt, .env.example", "Git; segredos fora do repositório (.gitignore)"],
        ["Versões", "Tags do Git (v1.0.0)", "Versionamento semântico; baseline marcada na entrega"]], [3.8, 4.7, 7.5])
    S += quadro("Processo de controle de mudanças", [
        ["Etapa", "Descrição"],
        ["1. Solicitação", "A mudança (correção ou melhoria) é registrada com descrição e motivo"],
        ["2. Análise de impacto", "A matriz de rastreabilidade identifica requisitos, regras, casos de uso, testes e código afetados"],
        ["3. Aprovação", "Mudanças que alteram requisitos ou regras exigem atualização da documentação antes de codificar"],
        ["4. Implementação", "Alteração feita em commit pequeno e descritivo (fix, feat, docs)"],
        ["5. Verificação", "Execução de todos os testes (regressão) e criação de teste para o defeito corrigido"],
        ["6. Registro", "Atualização do registro de defeitos e da documentação; nova tag se houver nova versão"]], [3.8, 12.2])

    # ===================================================== 5 APLICAÇÃO PRÁTICA E RESULTADOS
    S += [H1("5 APLICAÇÃO PRÁTICA E RESULTADOS"), H2("5.1 Ambiente e método"),
          P("Os testes foram executados de forma automatizada e são reproduzíveis por qualquer pessoa que "
            "clone o repositório. Os casos de teste foram derivados dos requisitos (caixa-preta), usando "
            "as técnicas de partição de equivalência e análise de valor-limite, e complementados por testes "
            f"exploratórios. O Quadro {nq()} descreve o ambiente da execução registrada neste relatório "
            f"({data_hoje}).")]
    S += quadro("Ambiente de execução dos testes", [
        ["Item", "Valor"],
        ["Sistema operacional", platform.platform()],
        ["Python", platform.python_version()],
        ["Flask", versao_flask],
        ["SQLite", sqlite3.sqlite_version],
        ["Ferramentas", "unittest (testes), trace (cobertura), ast (complexidade), cliente de teste do Flask"],
        ["Comandos", "python -m unittest -v; python scripts/testes_exploratorios.py; python scripts/medir_metricas.py"]],
        [4.0, 12.0])

    tecnicas = {
        "CT01": ("RF01", "Partição de equivalência (entrada válida)"),
        "CT02": ("RN01", "Partição de equivalência (código duplicado)"),
        "CT03": ("RN03", "Partição de equivalência (preço negativo, nome vazio, texto no lugar de número)"),
        "CT04": ("RF02", "Partição de equivalência (busca com e sem resultado)"),
        "CT05": ("RF03, RN07", "Verificação de estado (saldo preservado)"),
        "CT06": ("RF04, RN04", "Valor-limite (saída igual ao saldo e posterior exclusão)"),
        "CT07": ("RF06", "Partição de equivalência (entrada válida)"),
        "CT08": ("RF07, RN02", "Valor-limite (saída igual ao saldo mais 1)"),
        "CT09": ("RF07, RF08", "Partição de equivalência (saída válida e histórico)"),
        "CT10": ("RF09, RN05", "Partição de equivalência (acima e abaixo do mínimo)"),
        "CT11": ("RF05, RN06", "Partição de equivalência (duplicada, vazia e válida)"),
        "CT12": ("Interface", "Cenário ponta a ponta pelas rotas HTTP"),
        "CT13": ("RF06, RN03", "Valor-limite (0 e negativos) e entradas não numéricas"),
        "CT14": ("Interface", "Teste de fumaça das cinco páginas principais"),
        "CT15": ("RNF01", "Medição de desempenho com 1.000 produtos"),
        "CT16": ("RN03", "Valor-limite superior (regressão do defeito D02)"),
        "CT17": ("RF02", "Entradas especiais (regressão do defeito D03)"),
        "CT18": ("RF03, RF04, RN04", "Cenário de edição e exclusão pela interface (regressão do D01)"),
        "CT19": ("RN01, RN06", "Entradas inválidas e duplicidades pelas rotas"),
    }
    S += [H2("5.2 Testes funcionais"),
          P(f"O Quadro {nq()} apresenta os {ct_total} casos de teste automatizados, o requisito ou regra "
            f"verificado, a técnica empregada e o resultado da execução. Foram aprovados {ct_ok} de "
            f"{ct_total} casos ({pct(ct_ok, ct_total)}). A saída completa está em "
            "<font name='Courier'>docs/evidencias/saida_testes.txt</font>.")]
    linhas = [["ID", "Requisito / regra", "Técnica", "Resultado"]]
    for cid in sorted(tecnicas):
        req, tec = tecnicas[cid]
        linhas.append([cid, req, tec, f"<b>{status.get(cid, 'NÃO EXECUTADO')}</b>"])
    S += quadro("Casos de teste funcionais e resultados", linhas, [1.2, 3.0, 9.4, 2.4])
    S += [P(f"O Quadro {nq()} mostra a cobertura de linhas obtida por esses testes em cada módulo.")]
    linhas = [["Módulo", "Linhas executáveis", "Linhas executadas", "Cobertura"]]
    for mod, (ok_l, tot_l) in met["cobertura_modulos"].items():
        linhas.append([mod, str(tot_l), str(ok_l), pct(ok_l, tot_l)])
    linhas.append(["<b>Total</b>", f"<b>{met['cobertura_total']}</b>", f"<b>{met['cobertura_ok']}</b>",
                   f"<b>{met['cobertura_pct']:.0f}%</b>"])
    S += quadro("Cobertura de linhas por módulo", linhas, [6.0, 3.6, 3.6, 2.8])

    # ---- desempenho
    S += [H2("5.3 Testes não funcionais"), H2("5.3.1 Desempenho (eficiência)"),
          P(f"Com 1.000 produtos cadastrados, foram medidos os tempos das operações principais "
            f"(Quadro {nq()}). As requisições HTTP foram simuladas com o cliente de teste do Flask, sem "
            "latência de rede; em um navegador, soma-se o tempo de transmissão e de renderização.")]
    S += quadro("Resultados de desempenho com 1.000 produtos", [
        ["Operação", "Resultado medido", "Meta"],
        ["Listar todos os produtos (camada de serviço)", f"{desemp['listar_ms']:.1f} ms", "até 2.000 ms (RNF01)"],
        ["Buscar produtos por texto", f"{desemp['buscar_ms']:.1f} ms", "até 2.000 ms (RNF01)"],
        ["Cadastrar produto (média)", f"{desemp['cadastro_ms_por_produto']:.2f} ms por produto", "–"],
        ["Registrar movimentação (média)", f"{desemp['movimentacao_ms_por_operacao']:.2f} ms por operação", "–"],
        ["Calcular resumo do painel", f"{desemp['resumo_ms']:.1f} ms", "–"],
        [f"Resposta HTTP da listagem (média de {desemp['requisicoes']} requisições)", f"{desemp['http_lista_ms']:.1f} ms", "até 500 ms"],
        [f"Resposta HTTP do painel (média de {desemp['requisicoes']} requisições)", f"{desemp['http_painel_ms']:.1f} ms", "–"]],
        [8.0, 4.8, 3.2])
    S += [P("Todos os tempos ficaram muito abaixo das metas, o que é esperado para uma base pequena em "
            "SQLite local. O teste de carga com muitos usuários simultâneos não foi realizado, pois o "
            "sistema foi delimitado para uso local por poucos operadores.")]

    # ---- usabilidade
    S += [H2("5.3.2 Usabilidade"),
          P(f"A usabilidade foi avaliada por análise de tarefas (Quadro {nq()}) e por avaliação heurística "
            f"com base nas dez heurísticas de Nielsen (1993) (Quadro {nq() + 1}). As contagens consideram "
            "cliques de navegação e confirmação, excluindo digitação e seleção de itens em listas.")]
    S += quadro("Análise de tarefas principais", [
        ["Tarefa", "Caminho", "Cliques"],
        ["Cadastrar categoria", "Menu Categorias, digitar nome, Cadastrar", "2"],
        ["Cadastrar produto", "Menu Produtos, Novo produto, preencher, Salvar", "3"],
        ["Registrar saída", "Menu Movimentar, escolher produto, tipo e quantidade, Registrar", "2"],
        ["Consultar histórico de um produto", "Menu Histórico, escolher produto, Filtrar", "2"],
        ["Repor produto em alerta", "Painel (tela inicial), Repor, informar quantidade, Registrar", "2"],
        ["Excluir produto", "Menu Produtos, Excluir, confirmar", "3"]], [4.6, 9.4, 2.0])
    S += quadro("Avaliação heurística de usabilidade", [
        ["Heurística de Nielsen", "Evidência no sistema", "Resultado"],
        ["1. Visibilidade do estado do sistema", "Mensagens de sucesso e erro em todas as ações; novo saldo informado", "Atendida"],
        ["2. Correspondência com o mundo real", "Termos do domínio em português: produto, entrada, saída, saldo", "Atendida"],
        ["3. Controle e liberdade do usuário", "Botão Cancelar nos formulários e confirmação antes de excluir", "Atendida"],
        ["4. Consistência e padrões", "Layout, botões e cores padronizados em todas as telas", "Atendida"],
        ["5. Prevenção de erros", "Campos obrigatórios, limites numéricos e bloqueio de saída acima do saldo", "Atendida"],
        ["6. Reconhecimento em vez de lembrança", "Listas de seleção mostram código, nome e saldo do produto", "Atendida"],
        ["7. Flexibilidade e eficiência de uso", "Sem atalhos de teclado nem paginação das listas", "Parcial"],
        ["8. Estética e design minimalista", "Telas enxutas, sem elementos desnecessários", "Atendida"],
        ["9. Ajuda a reconhecer e corrigir erros", "Mensagens claras em português e formulário mantém os dados digitados", "Atendida"],
        ["10. Ajuda e documentação", "Apenas README; não há ajuda dentro do sistema", "Parcial"]], [5.2, 8.4, 2.4])
    caps = os.path.join(PASTA_DOCS, "capturas")
    S += [P(f"A Figura {nf()} mostra o painel inicial e a Figura {nf() + 1} mostra a mensagem exibida ao "
            "usuário quando uma saída excede o saldo (regra RN02), exemplos das heurísticas 1, 5 e 9."),
          figura("Painel inicial com resumo e alertas", os.path.join(caps, "painel.png"), 13, 7.5),
          figura("Mensagem de erro para saída maior que o saldo", os.path.join(caps, "erro.png"), 13, 7.5)]

    # ---- segurança e robustez
    S += [H2("5.3.3 Segurança e robustez"),
          P(f"Os {len(te)} testes exploratórios do Quadro {nq()} submetem o sistema a entradas inesperadas, "
            f"maliciosas e extremas. Na execução registrada, {te_ok} de {len(te)} foram aprovados.")]
    linhas = [["ID", "Teste", "Resultado esperado", "Resultado obtido", "Status"]]
    for t in te:
        linhas.append([t["id"], t["descricao"], t["esperado"], t["obtido"], "<b>Aprovado</b>" if t["ok"] else "<b>REPROVADO</b>"])
    S += quadro("Testes exploratórios de segurança e robustez", linhas, [1.1, 5.0, 3.8, 4.2, 1.9])

    # ---- portabilidade
    S += [H2("5.3.4 Portabilidade"),
          P(f"O sistema depende de uma única biblioteca externa (Flask, listada em "
            "<font name='Courier'>requirements.txt</font>) e usa o SQLite, que acompanha o Python, sem servidor de "
            f"banco de dados. A execução completa foi verificada no sistema {platform.system()}. A "
            "verificação em um segundo sistema operacional (Windows ou macOS), seguindo as instruções do "
            "README, ainda precisa ser registrada, e por isso a métrica M14 é avaliada como parcial.")]

    # ---- defeitos
    S += [H2("5.4 Registro de defeitos"),
          P(f"O Quadro {nq()} registra os três defeitos encontrados, segundo o modelo definido no PGQS. "
            "Todos foram corrigidos, e cada correção recebeu um teste de regressão.")]
    S += quadro("Registro de defeitos", [
        ["ID", "Descrição", "Como foi encontrado", "Severidade", "Causa e correção", "Regressão / status"],
        ["D01", "O formulário de edição de produto falhava ao exibir os dados atuais (erro de template).",
         "Revisão de código, antes da primeira execução dos testes", "Alta",
         "O template usava .get em um registro do banco, que não possui esse método. Correção: converter o registro em dicionário em routes.py.",
         "CT18; corrigido"],
        ["D02", "Quantidade ou preço muito grande (10^30) causava OverflowError e erro HTTP 500.",
         "Teste exploratório TE04 (falha na primeira execução)", "Alta",
         "A validação não tinha limite superior. Correção: limite máximo de 1.000.000.000 em services.py.",
         "CT16 e TE04; corrigido"],
        ["D03", "A busca por “%” ou “_” retornava todos os produtos, pois os curingas do LIKE eram interpretados.",
         "Teste exploratório TE03 (falha na primeira execução)", "Baixa",
         "Caracteres especiais não eram escapados. Correção: cláusula ESCAPE no SQL e escape do termo.",
         "CT17 e TE03; corrigido"]], [1.0, 3.5, 2.8, 2.1, 4.6, 2.0])
    densidade = 3 / (met["loc_app"] / 1000)
    S += [P(f"Foram registrados 3 defeitos em {met['loc_app']} linhas de código Python da aplicação, ou "
            f"cerca de {densidade:.1f} defeitos por mil linhas (KLOC). Dois dos três defeitos (D02 e D03) "
            "só apareceram nos testes exploratórios, não nos testes derivados dos requisitos, o que mostra "
            "que testar apenas o comportamento esperado não basta. O defeito D01, por sua vez, foi achado "
            "por revisão de código antes mesmo da execução, o que confirma o valor da verificação estática. "
            "A densidade é apenas um indicador de referência, pois o sistema é pequeno e a amostra de defeitos é reduzida.")]

    # ---- análise das métricas
    comp_media, comp_max = met["complexidade_media"], met["complexidade_max"]
    rf_ok = 9 if ct_ok == ct_total else 0
    dependencias = sum(1 for linha in open(os.path.join(RAIZ, "requirements.txt"), encoding="utf-8")
                       if linha.strip() and not linha.startswith("#"))

    def st(cond, parcial=False):
        return "Atendida" if cond else ("Parcial" if parcial else "Não atendida")
    S += [H2("5.5 Análise dos resultados frente às métricas"),
          P(f"O Quadro {nq()} compara o resultado de cada métrica do PGQS com a meta definida.")]
    S += quadro("Metas do PGQS e resultados obtidos", [
        ["Cód.", "Métrica", "Meta", "Resultado", "Situação"],
        ["M01", "Completude funcional", "100%", f"{rf_ok} de 9 RF ({pct(rf_ok, 9)})", st(rf_ok == 9)],
        ["M02", "Aprovação nos testes funcionais", "100%", f"{ct_ok} de {ct_total} ({pct(ct_ok, ct_total)})", st(ct_ok == ct_total)],
        ["M03", "Defeitos críticos ou altos abertos", "0", "0 (D01 e D02 corrigidos)", st(True)],
        ["M04", "Tolerância a falhas (entradas inválidas tratadas)", "100%", f"{te_ok} de {len(te)} ({pct(te_ok, len(te))})", st(te_ok == len(te))],
        ["M05", "Máximo de cliques por tarefa", "3 ou menos", "3", st(True)],
        ["M06", "Heurísticas plenamente atendidas", "8 de 10 ou mais", "8 de 10 (2 parciais)", st(True)],
        ["M07", "Tempo de listagem e busca (1.000 produtos)", "2 s ou menos", f"{max(desemp['listar_ms'], desemp['buscar_ms']):.1f} ms", st(max(desemp['listar_ms'], desemp['buscar_ms']) <= 2000)],
        ["M08", "Resposta HTTP da listagem", "500 ms ou menos", f"{desemp['http_lista_ms']:.1f} ms", st(desemp['http_lista_ms'] <= 500)],
        ["M09", "Complexidade ciclomática", "média 5 ou menos; máx. 10", f"média {comp_media}; máx. {comp_max}", st(comp_media <= 5 and comp_max <= 10)],
        ["M10", "Cobertura de linhas", "80% ou mais", f"{met['cobertura_pct']:.0f}%", st(met['cobertura_pct'] >= 80)],
        ["M11", "Linhas acima de 100 colunas", "0", str(met["linhas_longas"]), st(met["linhas_longas"] == 0)],
        ["M12", "Regras identificáveis no código", "7 de 7", f"{met['rn_marcadas']} de 7", st(met["rn_marcadas"] == 7)],
        ["M13", "Dependências externas", "2 ou menos", str(dependencias), st(dependencias <= 2)],
        ["M14", "Sistemas operacionais verificados", "2 ou mais", "1", st(False, parcial=True)]],
        [1.1, 5.4, 3.4, 4.0, 2.1])
    S += [P(f"Treze das quatorze métricas atingiram a meta e uma (M14) foi atendida parcialmente. Entre os "
            f"pontos fortes estão a baixa complexidade (média {comp_media} e máximo {comp_max} por função), "
            f"a cobertura de {met['cobertura_pct']:.0f}% e o tratamento de todas as entradas inválidas "
            "testadas. Entre os pontos de melhoria, destacam-se:")]
    S += alineas([
        f"a cobertura do módulo <font name='Courier'>db.py</font> é a mais baixa "
        f"({pct(*met['cobertura_modulos']['app/db.py'])}), pois parte do código de conexão e encerramento não é "
        "exercitada diretamente pelos testes",
        f"apenas {met['funcoes_com_docstring']} de {met['funcoes_publicas']} funções públicas possuem docstring "
        f"({pct(met['funcoes_com_docstring'], met['funcoes_publicas'])}), o que prejudica a analisabilidade",
        "a usabilidade foi avaliada pelo próprio autor, sem testes com usuários reais; recomenda-se aplicar o "
        "questionário SUS (<i>System Usability Scale</i>) a alguns usuários em uma próxima rodada",
        "a verificação em um segundo sistema operacional e os testes de carga com acessos simultâneos ainda "
        "não foram realizados",
    ])
    S += [H2("5.6 Avaliação final de aceitação"),
          P(f"O Quadro {nq()} verifica os critérios de aceitação da seção 4.4.")]
    S += quadro("Situação dos critérios de aceitação", [
        ["ID", "Critério", "Situação"],
        ["CA01", "Requisitos essenciais implementados e aprovados", "Cumprido"],
        ["CA02", "Nenhum defeito crítico ou alto em aberto", "Cumprido"],
        ["CA03", "Regras RN01 a RN07 aplicadas e verificadas", "Cumprido"],
        ["CA04", "Entradas inválidas sem falha não tratada", "Cumprido (após correção do D02)"],
        ["CA05", "Requisitos não funcionais verificados com evidência", "Cumprido, com pendência em RNF03 (segundo sistema operacional)"],
        ["CA06", "Documentação consistente com a versão entregue", "Cumprido"],
        ["CA07", "Repositório com README, histórico de commits e sem segredos", "A confirmar na publicação no GitHub"]], [1.3, 8.2, 6.5])
    S += [P("Conclui-se que a versão 1.0 do sistema pode ser aceita, com duas pendências de baixo risco: "
            "registrar a execução em um segundo sistema operacional e confirmar o repositório público.")]

    # ===================================================== 6 CONSIDERAÇÕES FINAIS
    S += [H1("6 CONSIDERAÇÕES FINAIS"),
          P("O trabalho mostrou como as normas e os modelos de qualidade se traduzem em atividades concretas: "
            "o modelo da ISO/IEC 9126 organizou as métricas, o PGQS reuniu metas e critérios de aceitação "
            "para orientar a avaliação, e a execução produziu evidências comparáveis às metas. A correção dos três defeitos "
            "encontrados, com testes de regressão, ilustrou o processo de controle de mudanças."),
          P("Como lições, destacam-se que testes derivados apenas dos requisitos não bastam (os testes "
            "exploratórios encontraram defeitos relevantes), que a verificação estática encontra falhas cedo "
            "e que métricas definidas antecipadamente tornam a avaliação objetiva. Como trabalhos futuros, "
            "sugerem-se testes de usabilidade com usuários reais, testes de carga, verificação em outros "
            "sistemas operacionais e a adoção de integração contínua para executar os testes a cada commit.")]

    # ===================================================== REFERÊNCIAS
    S += [H1sn("REFERÊNCIAS")]
    refs = [
        "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 14724</b>: informação e documentação: trabalhos acadêmicos: apresentação. Rio de Janeiro: ABNT, 2011.",
        "FLASK. <b>Flask documentation</b>. [<i>S. l.</i>]: Pallets, 2026. Disponível em: https://flask.palletsprojects.com/. Acesso em: 28 nov. 2026.",
        "INTERNATIONAL ORGANIZATION FOR STANDARDIZATION; INTERNATIONAL ELECTROTECHNICAL COMMISSION. <b>ISO/IEC 25010</b>: systems and software engineering: systems and software quality requirements and evaluation (SQuaRE): system and software quality models. Geneva: ISO, 2011.",
        "NIELSEN, Jakob. <b>Usability engineering</b>. Boston: Academic Press, 1993.",
        "PRESSMAN, Roger S.; MAXIM, Bruce R. <b>Engenharia de software</b>: uma abordagem profissional. 8. ed. Porto Alegre: AMGH, 2016.",
        "PYTHON SOFTWARE FOUNDATION. <b>unittest</b>: unit testing framework. [<i>S. l.</i>]: PSF, 2026. Disponível em: https://docs.python.org/3/library/unittest.html. Acesso em: 28 nov. 2026.",
        "SOFTEX. <b>MPS.BR</b>: melhoria de processo do software brasileiro: guia geral MPS de software. Campinas: Softex, 2021.",
        "SOMMERVILLE, Ian. <b>Engenharia de software</b>. 9. ed. São Paulo: Pearson Prentice Hall, 2011.",
        "SQLITE. <b>About SQLite</b>. [<i>S. l.</i>]: SQLite Consortium, 2026. Disponível em: https://www.sqlite.org/about.html. Acesso em: 28 nov. 2026.",
    ]
    S += [P(r, gd.ref) for r in refs]

    # ===================================================== APÊNDICE
    S += [H1sn("APÊNDICE A – MODELOS DE REGISTRO UTILIZADOS NO PGQS"),
          P(f"O Quadro {nq()} apresenta o modelo de caso de teste e o Quadro {nq() + 1}, o de registro de defeito.", corpo_sr)]
    S += quadro("Modelo de caso de teste", [
        ["Campo", "Conteúdo"], ["Identificador", "CTnn"], ["Requisito / regra", "RFnn, RNnn ou RNFnn verificados"],
        ["Técnica", "Partição de equivalência, valor-limite, cenário ou medição"], ["Pré-condições", "Estado inicial do sistema"],
        ["Entrada", "Dados informados"], ["Resultado esperado", "Comportamento previsto na especificação"],
        ["Resultado obtido / status", "Resultado da execução e situação (aprovado ou reprovado)"]], [4.0, 12.0])
    S += quadro("Modelo de registro de defeito", [
        ["Campo", "Conteúdo"], ["Identificador", "Dnn"], ["Descrição", "O que ocorreu e como reproduzir"],
        ["Como foi encontrado", "Teste, revisão ou uso"], ["Severidade", "Crítica, alta, média ou baixa"],
        ["Causa e correção", "Origem do defeito e alteração feita"], ["Regressão / status", "Teste que protege a correção e situação"]],
        [4.0, 12.0])
    return S


if __name__ == "__main__":
    gd.SAIDA_PDF = SAIDA
    historia = construir()
    documento = gd.montar_documento()
    documento.multiBuild(historia)
    print("PDF gerado em:", SAIDA)
