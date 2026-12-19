# CLAUDE.md — Controle de Gastos Pessoais

## Descrição
API REST para registrar e consultar entradas e saídas financeiras pessoais.
Desenvolvida com **Spec-Driven Development (SDD)**: cada incremento é descrito por uma spec em
`specs/` (uma por etapa) e implementado somente depois de um plano aprovado.

## Stack
- Python 3.11+
- FastAPI (servidor: Uvicorn)
- Pydantic v2 (validação e modelos de entrada/saída)
- SQLite via `sqlite3` da biblioteca padrão (sem ORM)

## Como rodar
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn app.main:app --reload
```
- API: http://127.0.0.1:8000 — docs interativas: http://127.0.0.1:8000/docs
- Dashboard: http://127.0.0.1:8000/ — Health check: `GET /health` → `{"status": "ok"}`
- Alternativa que respeita as variáveis de ambiente: `python -m app` (ver "Deploy").

## Deploy
### Variáveis de ambiente (`app/config.py`) — nada de credencial/config sensível no código
| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `8000` | porta do servidor; inválida (não numérica ou fora de 1–65535) → erro na inicialização. O Render define sozinho. |
| `HOST` | `127.0.0.1` | interface; em servidor use `0.0.0.0` (o `startCommand` do Render já passa `--host 0.0.0.0`). |
| `DATABASE_PATH` | `gastos.db` | arquivo SQLite; a pasta é criada se não existir. |
| `MODO_DEMO` | desligado | `1` = somente leitura; banco vazio é populado com o seed. |

Rodar localmente com variáveis (PowerShell): `$env:PORT="9000"; $env:HOST="0.0.0.0"; python -m app`
— Linux/macOS: `PORT=9000 HOST=0.0.0.0 python -m app`. O app **não** lê `.env` sozinho; `.env.example` é só referência.

### Render (plataforma escolhida)
1. Subir o repositório para o GitHub (o `render.yaml` precisa estar na raiz).
2. No Render: **New → Blueprint** → escolher o repositório → **Apply**. O blueprint cria o serviço web com:
   `buildCommand: pip install -r requirements.txt`,
   `startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT`, `healthCheckPath: /health`,
   `PYTHON_VERSION=3.12.8`, `DATABASE_PATH=gastos.db` e `MODO_DEMO=1`.
   (Sem blueprint: **New → Web Service** e preencher os mesmos comandos/variáveis à mão.)
3. Esperar o deploy ficar "Live" e testar `https://<serviço>.onrender.com/health`, `/`, `/docs`, `/export.csv`.
- **Persistência — atenção:** no plano **free** o disco é efêmero — o `gastos.db` é apagado a cada
  deploy/reinício (e o serviço "dorme" após inatividade). Para manter dados: plano pago + **Disk**
  montado (ex.: `/var/data`) e `DATABASE_PATH=/var/data/gastos.db`. Banco externo está fora de escopo.
- `Procfile` tem o mesmo comando, para plataformas que o usam (Railway, Heroku etc.).

## Testes
```bash
pip install -r requirements-dev.txt
pytest            # suíte inteira (silenciosa: addopts = -q)
pytest -v         # um teste por linha
pytest tests/test_filtros.py -k combinacao   # um arquivo / um teste
```
- **Isolamento (obrigatório):** a fixture `banco_temporario` (`tests/conftest.py`) é `autouse` — em
  **todo** teste, `app.database.DB_PATH` aponta para `tmp_path/teste.db` via `monkeypatch`, mesmo que o
  teste crie seu próprio `TestClient`. Cada teste ganha um banco novo e vazio; o `gastos.db` **nunca** é
  usado. Use sempre `with TestClient(app)` (ou a fixture `client`) para rodar o lifespan (`init_db`).
- **Estrutura da suíte:**

  | Arquivo | Cobre |
  |---|---|
  | `tests/conftest.py` | fixtures `client` (banco temporário), `criar_categoria`, `criar_transacao` |
  | `tests/test_transacoes.py` | criar, listar (ordem), buscar, PUT, DELETE, 404, validações 422, persistência entre reinícios |
  | `tests/test_categorias.py` | criar/listar, nome repetido (acento/maiúsculas), categoria opcional, `categoria_id` inexistente, migração de banco antigo |
  | `tests/test_filtros.py` | cada filtro isolado, combinação dos 5, limites inclusivos, sem resultado → `[]`, parâmetros inválidos → 422, SQL injection |
  | `tests/test_relatorios.py` | `/saldo`, `/resumo` (totais, `por_categoria`, `null`), mês vazio, `mes` malformado/faltando |
  | `tests/test_exportacao.py` | CSV: headers, colunas e linhas, filtros alteram o conteúdo, 422, banco vazio, escape |
  | `tests/test_modo_demo.py` | modo demo: 403 na escrita, leitura nos dois modos, seed só em banco vazio, `/config` |
  | `tests/test_dashboard.py` | `GET /` serve o HTML (canvas, Chart.js, `/resumo`, `/transacoes`, `/categorias`, `/export.csv`), config por variáveis de ambiente |
- **Ao adicionar uma feature:** acrescente testes no arquivo do recurso (ou crie `tests/test_<recurso>.py`),
  parametrize os casos de erro e confira o corpo exato `{"erro": ...}`. A suíte deve passar inteira antes do commit.

## Estrutura de pastas
```
├── seed.py              # dados fictícios (também usado pelo modo demo)
├── CLAUDE.md            # este arquivo: convenções e decisões do projeto
├── README.md
├── requirements.txt     # dependências da aplicação
├── requirements-dev.txt # + pytest e httpx (testes)
├── pytest.ini           # pythonpath = ., testpaths = tests
├── render.yaml          # blueprint de deploy no Render
├── Procfile             # comando web para plataformas estilo Heroku
├── .env.example         # referência das variáveis de ambiente (não é lido pelo app)
├── app/
│   ├── __main__.py      # `python -m app` → uvicorn com HOST/PORT do ambiente
│   ├── config.py        # lê DATABASE_PATH, HOST, PORT do ambiente
│   ├── main.py          # cria o app FastAPI, lifespan (init_db), handlers, routers
│   ├── database.py      # conexão SQLite, SCHEMA e init_db()
│   ├── static/          # dashboard.html (servido em GET /)
│   ├── errors.py        # handlers de erro 422 {"erro": ...} e ErroValidacao
│   ├── routers/         # um módulo de rotas por recurso (registrado em main.py)
│   ├── repositories/    # acesso a dados (SQL) por recurso
│   └── schemas/         # modelos Pydantic por recurso
├── tests/               # suíte pytest (ver seção "Testes")
└── specs/               # specs de cada etapa (fonte da verdade das features)
```

## Convenções (obrigatórias)
- **Datas:** sempre ISO `YYYY-MM-DD` (entrada e saída).
- **Valores monetários:** 2 casas decimais — arredondar ao gravar e ao responder.
- **Tipo de transação:** sempre `"entrada"` ou `"saida"` (minúsculo, sem acento). Qualquer outro valor é erro de validação.
- **Erros de validação:** HTTP **422** com corpo exatamente `{ "erro": "<mensagem>" }`.
  - Nunca devolver o formato padrão `{"detail": [...]}` do FastAPI — o handler em `app/errors.py` já converte.
  - Para regras de negócio validadas manualmente: `raise erro_validacao("mensagem")`.
- **Banco:** SQLite em arquivo local (`gastos.db` na raiz; configurável pela variável `DATABASE_PATH`),
  criado na inicialização da app por `init_db()`. Tabelas declaradas em `SCHEMA` com `CREATE TABLE IF NOT EXISTS`.
- **Idioma:** nomes de domínio (rotas, campos, mensagens de erro) em português.

## Fluxo de trabalho (SDD)
1. Ler a spec da etapa em `specs/`.
2. Propor plano em plan mode e aguardar aprovação.
3. Implementar **apenas** o que a spec pede — não adiantar features de etapas futuras.
4. Verificar item a item os "Critérios de aceite" da spec.
5. Registrar novas decisões na seção abaixo.
6. Commit ao fim de cada etapa (spec versionada junto).

## Decisões registradas

### Registrar e listar transações
- **Acesso a dados:** `sqlite3` da biblioteca padrão (não SQLModel), SQL explícito em `app/repositories/`.
- **Tabela `transacoes`:** `id` INTEGER PK autoincrement, `data` TEXT (ISO), `descricao` TEXT,
  `valor` REAL, `tipo` TEXT.
- **Valor:** armazenado como `REAL`, arredondado com `round(valor, 2)` ao gravar e ao responder;
  exposto no JSON como número (não usar `Decimal`, que o Pydantic v2 serializa como string).
- **Ordenação de `GET /transacoes`:** `data DESC, id DESC` (mesma data → a criada por último primeiro).
- **Endpoints:** `POST /transacoes` (201 + objeto com `id`), `GET /transacoes` (lista).

### CRUD completo com validação
- **Endpoints novos:**
  - `GET /transacoes/{id}` → 200 ou 404. Não estava no contrato da spec, mas foi criado porque o
    critério "excluir e buscar depois retorna 404" precisa dele (decisão aprovada pelo usuário).
  - `PUT /transacoes/{id}` → 200 com o objeto atualizado ou 404. Exige **todos** os campos.
  - `DELETE /transacoes/{id}` → 204 sem corpo ou 404.
- **404:** corpo `{"erro": "transação não encontrada"}` — via `raise NaoEncontrado(...)` (`app/errors.py`),
  nunca `HTTPException` (que geraria `{"detail": ...}`).
- **Validação centralizada em `app/schemas/transacao.py`** (vale para POST e PUT):
  - `valor > 0`, finito, arredondado para 2 casas (se arredondar para 0.00 também é erro);
  - `tipo` ∈ {`entrada`, `saida`};
  - `data` só como texto `YYYY-MM-DD` e data existente (rejeita `15/12/2026`, `20261215`, timestamps, `2026-02-30`);
  - `descricao` é salva sem espaços nas pontas e não pode ficar vazia.
- **Mensagens de erro (422):** em português, formato `"<campo>: <mensagem>"`, só o **primeiro** erro.
  Ex.: `{"erro": "valor: deve ser maior que 0"}`, `{"erro": "tipo: deve ser 'entrada' ou 'saida'"}`.
  A tradução dos tipos de erro do Pydantic fica em `_MENSAGENS` (`app/errors.py`); erros dos
  validators próprios usam a mensagem do `ValueError`. No PUT, corpo inválido (422) é checado antes de id inexistente (404).

### Categorias (decisões tomadas antes de implementar)
- **(a) `categoria_id` na transação é OPCIONAL** (pode ser `null`/omitido em POST e PUT).
  - Por quê: a spec já obriga a coluna a aceitar nulo para as transações antigas; se fosse obrigatória
    nas novas, um PUT numa transação antiga (o PUT exige todos os campos) forçaria inventar uma
    categoria. Também evita ter de cadastrar categorias antes do primeiro lançamento.
  - Consequência: agregações futuras (resumo/dashboard) precisam tratar transações sem categoria.
- **(b) Filtro por categoria inexistente → `200` com lista vazia `[]`** (não 404).
  - Por quê: `?categoria=` é filtro sobre a coleção `/transacoes`, que existe; 404 fica reservado a
    recurso do caminho (`/transacoes/{id}`). Mantém coerência com filtros combinados (filtro sem
    resultado sempre devolve `[]`) e simplifica os clientes.
  - Custo aceito: nome digitado errado retorna `[]` sem aviso.

### Categorias (implementação)
- **Nomes comparados sem maiúsculas e sem acentos** (decisão aprovada pelo usuário): "Alimentação",
  "alimentacao" e "ALIMENTACAO" são a mesma categoria. Vale para o filtro e para a unicidade.
  - Tabela `categorias(id, nome, chave UNIQUE)`: `nome` como digitado (exibição); `chave` =
    `normalizar_nome(nome)` (`app/schemas/categoria.py`: NFKD sem acentos, `casefold`, espaços colapsados).
- **Endpoints:**
  - `POST /categorias` `{nome}` → `201 {id, nome}`; repetido → `422 {"erro": "nome: categoria já existe"}`;
    vazio → `422 {"erro": "nome: não pode ser vazio"}`.
  - `GET /categorias` → lista ordenada por nome (chave).
  - `GET /transacoes?categoria=<valor>` → só dígitos = filtra por id; senão, por nome (chave).
- **Transação:** campo `categoria_id` (int ou `null`) no corpo de POST/PUT e nas respostas.
  - `categoria_id` que não existe → `422 {"erro": "categoria_id: categoria inexistente"}`
    (checado antes do 404 do PUT).
  - `PUT` sem `categoria_id` → a transação fica sem categoria (PUT substitui tudo).
- **Banco:** `PRAGMA foreign_keys = ON` em toda conexão (`get_connection`). Bancos antigos são migrados
  em `init_db()` → `_migrar()` com `ALTER TABLE ... ADD COLUMN categoria_id` (antigas ficam `NULL`).
  Novas migrações entram em `_migrar()`, sempre verificando antes se já foram aplicadas.

### Saldo e resumo mensal
- **Contrato de resposta:**
  - `GET /saldo` → `{"entradas": 5000.0, "saidas": 550.34, "saldo": 4449.66}` (todas as transações).
  - `GET /resumo?mes=YYYY-MM` →
    ```json
    {"mes": "2026-08", "entradas": 5000.0, "saidas": 550.34, "saldo": 4449.66,
     "por_categoria": [{"categoria": "Alimentação", "total": 450.35},
                       {"categoria": "Transporte",  "total": 80.0},
                       {"categoria": null,          "total": 19.99}]}
    ```
  - Campos do resumo (todos sempre presentes; valores numéricos com 2 casas):

    | Campo | Tipo | Significado |
    |---|---|---|
    | `mes` | string `YYYY-MM` | o mês pedido, ecoado |
    | `entradas` | número | soma das transações `entrada` do mês |
    | `saidas` | número | soma das transações `saida` do mês |
    | `saldo` | número | `entradas - saidas` (pode ser negativo) |
    | `por_categoria` | lista | gastos (saídas) do mês por categoria; `[]` se não houver saídas |
    | `por_categoria[].categoria` | string ou `null` | nome da categoria; `null` = sem categoria |
    | `por_categoria[].total` | número | soma das saídas daquela categoria no mês |
- **`por_categoria` = só saídas** ("gastos"); a soma dos `total` é igual a `saidas`. Entradas não entram.
- **Transações sem categoria** aparecem como `{"categoria": null, ...}` (quem exibe escolhe o rótulo).
- `categoria` é o **nome** cadastrado (não o id). Ordem: `total DESC`, desempate pelo nome.
- **Mês vazio** → `200` com `0.0` nos totais e `por_categoria: []` (nunca erro).
- **`mes`** obrigatório; formato `YYYY-MM` com mês 01–12. Faltando → `422 "mes: campo obrigatório"`;
  malformado → `422 {"erro": "mes: deve estar no formato YYYY-MM"}`.
- **Cálculos sempre no SQL** (`app/repositories/relatorios.py`): `SUM` + `CASE`, `COALESCE(..., 0)` para
  conjunto vazio e `ROUND(..., 2)`; nada de laços de soma em Python. Mês da transação = `substr(data, 1, 7)`.

### Filtros avançados e testes
- **`GET /transacoes`** aceita, todos opcionais e combinados por **E**: `categoria`, `data_inicio`,
  `data_fim`, `valor_min`, `valor_max`. Modelo `FiltrosTransacao` (`app/schemas/transacao.py`), recebido
  como `Annotated[FiltrosTransacao, Query()]`.
- **Limites inclusivos:** `data_inicio <= data <= data_fim` e `valor_min <= valor <= valor_max`
  (limites iguais são válidos).
- **422:**
  - período invertido → `{"erro": "data_fim: deve ser maior ou igual a data_inicio"}`;
  - faixa invertida → `{"erro": "valor_max: deve ser maior ou igual a valor_min"}`;
  - data inválida → mesmas mensagens da transação (`validar_data_iso`, reutilizada);
  - valor não numérico/infinito → `"deve ser um número"`; negativo → `"deve ser maior ou igual a 0"`.
- `categoria` mantém a regra de categorias (id ou nome normalizado; inexistente → `[]`). Sem resultado → `200 []`.
  - É id **só se for dígitos ASCII** (`isascii() and isdigit()`): `"²"` ou `"١"` são tratados como nome.
  - Id maior que o INTEGER do SQLite (`2**63-1`) → `[]` (antes dava erro 500; achado da revisão).

### Exportação CSV, dashboard e deploy
- **`GET /export.csv`** (`app/routers/exportacao.py`): mesmos filtros e mesma validação 422 de
  `GET /transacoes` (reusa `FiltrosTransacao` e `repositories/transacoes.listar`), mesma ordem.
  - Colunas: `id,data,descricao,valor,tipo,categoria_id` — `valor` com 2 casas (`150.50`),
    `categoria_id` vazio quando nulo. Sem transações → só o cabeçalho.
  - Módulo `csv` da biblioteca padrão; separador vírgula; UTF-8 sem BOM; aspas/vírgulas/quebras escapadas pelo `csv`.
  - Headers: `Content-Type: text/csv; charset=utf-8`, `Content-Disposition: attachment; filename="extrato.csv"`.
- **Dashboard em `GET /`** (`app/static/dashboard.html`, servido por `FileResponse`, fora do OpenAPI):
  HTML/CSS/JS num arquivo só, sem framework, **Chart.js 4.4.1 por CDN** (jsDelivr, versão fixa).
  "Gestão de Finanças", **tema escuro** (fundo `#1a1a2e`, cards `#16213e`/borda `#2a3a5c`, texto
  `#e0e0e0`/`#8899aa`, destaque `#4fc3f7`, verde `#66bb6a`, vermelho `#ef5350`).
  - Tudo é do **mês selecionado** (`input type="month"` no header, abre no mês atual); trocar o mês
    recarrega cards, gráfico, tabela e link do CSV. Período = dia 1 até o último dia do mês.
  - Cartões Entradas/Saídas/Saldo **do mês** (`GET /resumo?mes=`). `/saldo` (total geral) não é usado
    pelo dashboard — decisão aprovada pelo usuário.
  - Rosca dos gastos por categoria (`por_categoria` do `/resumo`) com legenda HTML ao lado (nome + valor);
    `categoria: null` → "Sem categoria" (cinza); mês sem gastos → "Nenhum gasto neste mês."
  - Botão "+ Nova transação" abre/fecha um formulário (data, tipo, descrição, valor, categoria via
    `GET /categorias` + "Sem categoria" = `null`). Criar → `POST /transacoes`; editar reaproveita o
    mesmo formulário preenchido → `PUT /transacoes/{id}`. Erro da API exibe o texto de `{"erro": ...}`.
  - Tabela do mês (`GET /transacoes?data_inicio=…&data_fim=…`): Data, Descrição, Categoria, Tipo,
    Valor, Ações (Editar / Excluir com `confirm()` → `DELETE /transacoes/{id}`).
  - Link "Exportar CSV do mês" (`/export.csv?data_inicio=…&data_fim=…`).
  - Dados inseridos via `textContent`/`createElement` (nunca `innerHTML` com dados); valores em `R$`
    (pt-BR); datas exibidas `DD/MM/AAAA` (conversão por texto, sem `Date`, para evitar fuso).
- **Config e deploy:** ver seção "Deploy". `init_db()` cria a pasta do `DATABASE_PATH` se faltar.
- **SQL dinâmico seguro** (`repositories/transacoes.py::listar`): lista de trechos fixos + lista de
  parâmetros vinculados (`?`), unidos com `" AND "`. Nunca concatenar valor do usuário no SQL.

### Modo demo (somente leitura)
- **`MODO_DEMO`:** só o valor `"1"` liga. Ligado no `render.yaml` (deploy público).
- **Bloqueio:** middleware em `app/main.py` recusa qualquer método que não seja `GET`, `HEAD` ou `OPTIONS`
  com `403 {"erro": "modo demo: somente leitura"}`, antes da validação e do 404.
- **Seed:** na inicialização, `seed.popular_se_vazio()` insere os dados só se não houver transações nem
  categorias. `python seed.py` continua apagando e recriando.
- **`GET /config`** → `{"modo_demo": bool, "mes_inicial": "YYYY-MM" | null}`. Em modo demo, `mes_inicial` é o
  último mês com dados; fora dele, `null` (o dashboard abre no mês atual). `/health` não mudou.
- **Dashboard em modo demo:** aviso "Demonstração: somente leitura"; sem "+ Nova transação" e sem a coluna Ações.
