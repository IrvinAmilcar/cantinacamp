# CantinaCamp — Contexto para continuidade (handoff de IA)

Documento técnico para qualquer pessoa (ou agente de IA) retomar o projeto.
Resume o **o quê**, o **porquê** das decisões e os **cuidados** ao mexer no código.
Para a visão geral do produto, ver [README.md](README.md).

---

## 1. Status atual

- **Backend:** completo e testado (FastAPI + SQLAlchemy + SQLite). `31+` testes
  pytest passando. Cobre todas as regras de negócio.
- **Frontend:** completo (React + Vite + Tailwind). Build OK. Todas as telas
  funcionando: onboarding, PDV (com compra conjunta), pessoas + extrato,
  importação CSV, lanches, painel, encerramento com export PDF.
- **Integração:** o backend serve a SPA buildada (`frontend/dist`) na mesma porta
  8000. Persistência verificada (desligar/religar mantém os dados; auditoria bate).
- **Pendências/ideias:** ver seção 10.

## 2. Stack

| Camada | Tecnologia |
|---|---|
| Frontend | React 18, Vite 5, Tailwind v4 (`@tailwindcss/vite`), lucide-react, jsPDF + jspdf-autotable |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.0 (estilo `Mapped`), Pydantic v2, Uvicorn |
| Banco | SQLite (arquivo), modo WAL |

## 3. Como rodar

```bash
# Backend (API + serve a SPA buildada) em http://localhost:8000
cd backend
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000

# Testes
.venv/Scripts/python -m pytest

# Demonstração ponta a ponta (banco temporário, valores em R$)
.venv/Scripts/python demo.py

# Frontend em modo dev (hot reload) em http://localhost:5173
cd frontend
npm run dev          # fala com a API em http://<host>:8000
npm run build        # gera frontend/dist (servido pelo backend)
```

- `iniciar.bat` (raiz) faz tudo para o usuário final: prepara venv, builda o
  front se faltar, sobe o servidor e abre o navegador.
- **Resetar o banco:** parar o servidor (ele trava o arquivo), apagar
  `backend/data/`, subir de novo (recria vazio → tela "Informe seu nome").

## 4. Estrutura de pastas

```
backend/app/
  config.py     caminhos e env vars (DATA_DIR, DB_PATH, backup, CORS, SEED)
  database.py   engine SQLite: WAL, foreign_keys, busy_timeout, BEGIN IMMEDIATE
  models.py     Person, Snack, Operator, Sale, SaleItem, Transaction
  schemas.py    Pydantic v2 (entrada/saída; dinheiro em centavos)
  services.py   REGRAS DE NEGÓCIO (todas as operações atômicas de saldo)
  reports.py    dashboard, daily, closing
  backup.py     backup automático (thread) + make_backup()
  seed.py       dados de exemplo (só se CANTINA_SEED=1 e banco vazio)
  main.py       app FastAPI, CORS, lifespan, mount da SPA, /health
  routers/      setup, people, snacks, operators, sales, transactions, reports

frontend/src/
  api.js          cliente HTTP (base = VITE_API_URL || http://hostname:8000)
  money.js        brl(cents), toCents(reais), centsToInput(cents)
  state.jsx       OperatorProvider (operador atual) + ToastProvider
  hooks.js        useDebounce, splitEqually
  App.jsx         shell: onboarding OU layout + abas (navegação por estado, sem router)
  components/     ui.jsx, Onboarding.jsx, Layout.jsx, PeoplePicker.jsx, ImportCampers.jsx
  pages/          Caixa.jsx, People.jsx, Snacks.jsx, Dashboard.jsx, Closing.jsx
```

## 5. Modelo de dados (SQLite)

Tudo em **centavos inteiros**. Tabelas:

- **people**: `id, type('camper'|'staff'), name, room, responsible,
  balance_cents, initial_balance_cents, final_disposition('refund'|'offering'|NULL),
  active, created_at`
  - CHECK: `type IN ('camper','staff')`
  - CHECK: `type='staff' OR balance_cents >= 0`  ← acampante nunca negativo
  - CHECK: `type='staff' OR responsible` não-vazio ← responsável obrigatório p/ acampante
- **snacks**: `id, name, price_cents, active, created_at` (CHECK price >= 0)
- **operators**: `id, name(unique), active, created_at` (admin = operador; sem senha)
- **sales**: `id, created_at, operator_id, total_cents, participant_count, note,
  reversed_by_sale_id, reversal_of_sale_id`
- **sale_items**: `id, sale_id, snack_id, name_snapshot, unit_price_cents, qty,
  line_total_cents` (preço **congelado** no momento da venda)
- **transactions** (LEDGER imutável, fonte da verdade do saldo):
  `id, person_id, type('deposit'|'purchase'|'reversal'), amount_cents (SINALIZADO:
  deposit +, purchase −, reversal sinal oposto), created_at, operator_id, sale_id,
  note, reverses_transaction_id`

**Invariante central:** `Person.balance_cents == SUM(transactions.amount_cents)`
da pessoa. O `balance_cents` é só um **cache**, atualizado dentro da MESMA
transação SQL da movimentação (ver `services.py`). `GET /admin/audit` recalcula
do ledger e aponta divergências.

## 6. Regras de negócio (em `services.py`)

- `create_person`: acampante pode ter saldo inicial (gera um `deposit`); staff
  sempre começa em 0. `operator_id` obrigatório quando há saldo inicial.
- `add_credit`: cria `deposit` (+). Acampante = recarga (saldo só sobe). Staff =
  acerto/pagamento que reduz a dívida.
- `create_sale` (individual ou conjunta): valida operador, resolve itens com
  preço atual (congela), exige `soma(parcelas) == total`, checa o **piso por
  participante** (acampante não pode ficar negativo; staff pode), e então grava
  `sale` + `sale_items` + N linhas de `transaction` (purchase, −) atualizando os
  saldos. Tudo numa transação → **all-or-nothing**.
- `reverse_sale`: cria uma venda-estorno + transações reversas (+), marca a venda
  original como estornada. Não estorna estorno nem venda já estornada.
- `reverse_deposit`: estorna um depósito (recarga errada); bloqueado se deixaria
  acampante negativo.
- `_apply_delta`: aplica variação no cache validando o piso por tipo.

`operator_id` é **obrigatório** em venda, recarga e estorno (rastreabilidade).

## 7. API (resumo)

```
GET    /health
GET    /setup                         { needs_setup, operators, campers, staff, snacks }

GET    /people?type=&search=&active=
POST   /people                        cria (acampante c/ saldo inicial exige operator_id)
GET    /people/{id}
PATCH  /people/{id}                   edita cadastro (NUNCA saldo)
PATCH  /people/{id}/disposition       refund | offering | null
POST   /people/{id}/credit            { amount_cents, operator_id }
GET    /people/{id}/statement         saldo inicial/atual, totais, histórico
GET    /people/{id}/transactions

GET/POST/PATCH/DELETE  /snacks[/id]
GET/POST/DELETE        /operators[/id]

POST   /sales                         { items[], allocations[], operator_id }
GET    /sales?limit=
GET    /sales/{id}                    + items
GET    /sales/{id}/allocations        quanto cada participante pagou
POST   /sales/{id}/reverse            { operator_id }
POST   /transactions/{id}/reverse     estorno de depósito { operator_id }

GET    /reports/dashboard
GET    /reports/daily?day=YYYY-MM-DD
GET    /reports/closing
GET    /admin/audit
POST   /admin/recompute/{person_id}
POST   /admin/backup

/  (catch-all)  → serve frontend/dist se existir
```

Toda comunicação de dinheiro é em **centavos (int)**.

## 8. Decisões de produto já tomadas (com o porquê)

1. **Saldo = coluna cache + atualização atômica** (não recalcula via SUM a cada
   leitura). Rápido para o PDV; reconstruível por auditoria.
2. **Dinheiro em centavos inteiros**; nunca float. Conversão p/ R$ só na exibição.
3. **SQLite WAL + BEGIN IMMEDIATE** desde o v1, para suportar 2 quiosques sem
   corromper saldo (mesmo sem usar 2 ainda).
4. **Operador = admin, modelo plano** (todos podem tudo), **sem senha** no v1.
5. **`operator_id` obrigatório** nas operações de dinheiro (rastreabilidade).
6. **Sem operação de devolução no app.** No fim, cada acampante recebe um
   `final_disposition` (devolver/oferta) e o **relatório de encerramento** soma os
   grupos. O saldo do acampante **nunca diminui manualmente**.
7. **Responsável obrigatório** para acampante (validação + CHECK no banco).
8. **Login do operador: sempre perguntar ao abrir** o app. O operador NÃO
   persiste logado entre recarregamentos; guardamos só o **último** operador
   (`localStorage: cantinacamp.lastOperator`) para destacá-lo na tela. Dentro da
   sessão (navegando entre abas) não pergunta de novo.
9. **Importação de acampantes via CSV/planilha** (separador `;`, colunas
   `nome;quarto;responsavel;saldo`, saldo opcional em reais), com pré-visualização.
10. **Export PDF** do encerramento via jsPDF + jspdf-autotable.

## 9. Convenções e cuidados (gotchas)

- **Nunca** enviar/receber float de dinheiro pela API — só `*_cents` inteiros.
- O backend usa **`create_all`** (sem Alembic). Alterar o schema (novas colunas/
  CHECKs) exige recriar o banco. **Não há dados de produção ainda**, então tudo
  bem; se o sistema for usado de verdade e o schema mudar, adotar **migrações
  (Alembic)** ou um script de migração.
- O mount de `StaticFiles` em `/` deve ser o **último** (catch-all) para não
  engolir as rotas da API. Já está assim em `main.py`.
- `data/` (banco + backups) é **gerado em runtime** e está no `.gitignore`. Idem
  `frontend/dist`, `node_modules`, `backend/.venv`.
- Os arquivos `*.db-wal` e `*.db-shm` são normais do WAL; não apagar com o
  servidor rodando.
- Os testes definem `CANTINA_DATA_DIR` (banco temporário) **antes** de importar o
  app — ver `tests/conftest.py`. Operador é obrigatório, então há fixtures que já
  injetam `operator_id`.
- O bundle do front é grande (~600 kB) por causa do jsPDF/html2canvas. Aceitável
  para uso em rede local; se incomodar, fazer `import()` dinâmico do jsPDF ou
  `manualChunks`.
- Datas são exibidas com `toLocaleString('pt-BR')`; podem ter pequeno desvio de
  fuso (armazenadas em UTC). Não crítico.

## 10. Possíveis próximos passos

- **Excel** (.xlsx) export além do PDF (briefing menciona).
- **Autenticação** de operadores (hoje é só nome).
- **Migrações** (Alembic) se o schema evoluir em produção.
- UI para **editar/desativar** pessoas e **estornar venda/depósito** (endpoints já
  existem; falta tela). Há `GET /sales/{id}/allocations` e `POST /.../reverse`
  prontos.
- Tela de **fechamento diário** (endpoint `/reports/daily` já existe, sem UI).
- PDF também para **extrato individual** e **painel**.
- Importação de equipe (hoje só acampantes) e import via PDF.

## 11. Mapa rápido "quero mexer em X"

| Quero… | Mexer em |
|---|---|
| Nova regra de saldo/venda | `backend/app/services.py` |
| Novo campo numa entidade | `models.py` + `schemas.py` (+ recriar banco) |
| Novo endpoint | `backend/app/routers/*` + incluir em `main.py` |
| Novo relatório | `backend/app/reports.py` + router `reports.py` |
| Nova tela/fluxo | `frontend/src/pages/*` + aba em `Layout.jsx`/`App.jsx` |
| Formatação de dinheiro | `frontend/src/money.js` |
| Chamada de API no front | `frontend/src/api.js` |
| Tema/cores | `frontend/src/index.css` (`@theme`) |
```
