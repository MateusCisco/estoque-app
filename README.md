# Sistema de Controle de Estoque

Aplicação web simples para gerenciar produtos, categorias e movimentações de estoque (entradas e saídas), com alerta de estoque baixo. Desenvolvida como atividade avaliativa de **Projeto de Desenvolvimento de Software (N1 e N2 – 2026)**.

**Tecnologias:** Python 3.10+, Flask, SQLite, HTML/CSS (Jinja2) e `unittest`.

## Funcionalidades

| Código | Funcionalidade |
|--------|----------------|
| RF01 | Cadastrar produto |
| RF02 | Consultar/listar produtos (busca por nome ou código e filtro por categoria) |
| RF03 | Editar produto |
| RF04 | Excluir produto |
| RF05 | Cadastrar e listar categorias |
| RF06 | Registrar entrada de estoque |
| RF07 | Registrar saída de estoque |
| RF08 | Consultar histórico de movimentações |
| RF09 | Painel com resumo e alertas de estoque baixo |

A documentação técnica completa (requisitos, regras de negócio, UML, modelo ER, testes) está em `docs/`.

## Pré-requisitos

- [Python 3.10 ou superior](https://www.python.org/downloads/)
- [Git](https://git-scm.com/)

Não é necessário instalar servidor de banco de dados (o SQLite já acompanha o Python).

## Instalação

```bash
# 1) Clonar o repositório (substitua pelo link do seu repositório)
git clone https://github.com/SEU-USUARIO/estoque-app.git
cd estoque-app

# 2) Criar e ativar o ambiente virtual
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# Windows (cmd):         .venv\Scripts\activate.bat
# Linux / macOS:         source .venv/bin/activate

# 3) Instalar as dependências
pip install -r requirements.txt
```

## Configuração (variáveis de ambiente)

Copie o arquivo de exemplo e ajuste, se desejar:

```bash
# Linux / macOS
cp .env.example .env
# Windows (PowerShell)
Copy-Item .env.example .env
```

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `SECRET_KEY` | Chave usada pelo Flask para assinar mensagens de sessão | valor de desenvolvimento |
| `DATABASE_PATH` | Caminho do arquivo SQLite | `instance/estoque.db` |
| `FLASK_DEBUG` | `1` liga o modo de depuração | `0` |

O arquivo `.env` **não** é versionado (está no `.gitignore`). O banco é criado automaticamente na primeira execução.

## Execução

```bash
python run.py
```

Acesse **http://127.0.0.1:5000** no navegador.

### Dados de exemplo (opcional)

Para popular o sistema com categorias e produtos de demonstração:

```bash
python scripts/popular_exemplo.py
```

## Como testar as principais funcionalidades

1. Abra **Categorias** e cadastre uma categoria (ex.: "Papelaria").
2. Abra **Produtos → Novo produto**, preencha e salve (RF01). Tente repetir o mesmo código: o sistema bloqueia (RN01).
3. Na lista de produtos, use a busca/filtro (RF02), **Editar** (RF03) e **Excluir** (RF04 – só é permitido com saldo zero, RN04).
4. Abra **Movimentar** e registre uma **entrada** (RF06) e uma **saída** (RF07). Tente uma saída maior que o saldo: o sistema bloqueia (RN02).
5. Abra **Histórico** para ver as movimentações (RF08).
6. Abra o **Painel** para ver o resumo e os produtos com estoque baixo (RF09).

## Testes automatizados

```bash
python -m unittest -v
```

São 19 testes automatizados, identificados como `ct01` a `ct19`, que correspondem aos casos de teste CT01–CT19 da documentação técnica.

## Qualidade de software (testes exploratórios e métricas)

```bash
python scripts/testes_exploratorios.py   # robustez, segurança e desempenho (saída em JSON)
python scripts/medir_metricas.py         # cobertura, complexidade e tamanho do código (JSON)
```

## Estrutura do projeto

```
estoque-app/
├── app/
│   ├── __init__.py        # fábrica da aplicação Flask
│   ├── db.py              # conexão e criação do banco
│   ├── schema.sql         # estrutura das tabelas
│   ├── services.py        # regras de negócio e validações
│   ├── routes.py          # rotas HTTP (camada de apresentação)
│   ├── static/style.css
│   └── templates/         # telas HTML
├── docs/                  # documentação técnica (PDF) e diagramas
├── scripts/               # dados de exemplo, testes exploratórios e métricas
├── tests/                 # testes automatizados
├── .env.example
├── .gitignore
├── requirements.txt
├── run.py
└── README.md
```

## Segurança

Nenhuma senha, token ou credencial é publicada. Valores sensíveis devem ficar apenas no arquivo `.env` local.

## Autor

NOME DO ALUNO — Curso — Instituição — 2026
