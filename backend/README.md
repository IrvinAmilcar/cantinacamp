# CantinaCamp — Backend (FastAPI + SQLite)

API do sistema de gestão da cantina do acampamento. Funciona **offline em rede
local**, com banco SQLite em arquivo.

## Como rodar

Na raiz do projeto, dê duplo clique em **`iniciar_backend.bat`** (Windows).
Na primeira vez ele cria o ambiente Python e instala tudo sozinho.

Ou manualmente:

```bash
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- API: http://localhost:8000
- Documentação interativa (Swagger): http://localhost:8000/docs
- Outros quiosques na mesma rede: `http://IP-DO-PC:8000`

### Testes

```bash
cd backend
.venv/Scripts/python -m pytest
```

## Decisões de arquitetura (importantes)

| Decisão | Por quê |
|---|---|
| **Dinheiro em centavos (int)** | Float em dinheiro acumula erro de arredondamento. R$ 5,00 = `500`. A API só troca centavos. |
| **Saldo = soma das transações** | `Person.balance_cents` é só um **cache**, atualizado dentro da mesma transação SQL da movimentação. Reconstruível via `/admin/audit`. |
| **Histórico imutável** | Nunca UPDATE/DELETE em `transactions`. Estorno = nova transação reversa. |
| **SQLite WAL + `BEGIN IMMEDIATE`** | Serializa escritas → 2 quiosques ao mesmo tempo sem corromper saldo nem permitir saldo negativo por corrida. |
| **Preço congelado na venda** | `sale_items` guarda nome e preço do momento; mudar o cardápio não altera o histórico. |
| **Backup automático** | Cópia consistente do `.db` a cada 15 min (configurável) em `data/backups/`. |

## Regras de negócio por tipo de pessoa

| | **Acampante** (`camper`) | **Equipe** (`staff`) |
|---|---|---|
| Responsável | **Obrigatório** (pai/mãe) | Não exigido |
| Saldo inicial | Pré-pago (PIX → igreja) | Sempre 0 |
| Pode ficar negativo? | ❌ Nunca (compra bloqueada) | ✅ Sim (compra fiado) |
| Ajuste manual | Só **aumenta** (recarga) | Recarga = acerto da dívida |
| Fim do acampamento | Saldo restante → relatório (`devolver`/`oferta`) | Paga a dívida → relatório |

**Compra conjunta:** uma venda pode ter N participantes; o valor debitado de cada
um é definido manualmente. A soma das parcelas tem que bater com o total dos
itens, e se **qualquer acampante** do grupo ficar negativo, a venda inteira é
recusada (atômica).

## Identificação do operador (quem está operando)

- **Operador = admin** (modelo plano: todo adm pode cadastrar pessoas, lanches e
  outros adms). Sem senha no v1.
- `GET /setup` diz ao frontend se é **1ª inicialização** (`needs_setup: true`,
  nenhum operador → tela "Informe seu nome") ou um dia seguinte (`false` → tela
  "Quem está operando?", com opção de cadastrar quem faltou).
- Quem está operando "agora" é estado do **navegador** (cada quiosque pode ter um
  adm diferente ao mesmo tempo). O servidor não guarda sessão.
- **`operator_id` é obrigatório** em toda operação que mexe em dinheiro: venda,
  recarga, estorno e cadastro de acampante com saldo inicial.

## Principais endpoints

```
GET    /health
GET    /setup                               1a inicializacao? + contadores (onboarding)

GET    /people?type=&search=&active=        lista acampantes/equipe (busca por nome ou quarto)
POST   /people                              cria pessoa (acampante com saldo inicial exige operator_id)
GET    /people/{id}
PATCH  /people/{id}                         edita cadastro (NUNCA saldo)
PATCH  /people/{id}/disposition             define destino do saldo (refund/offering)
POST   /people/{id}/credit                  adiciona crédito (recarga / acerto) — exige operator_id
GET    /people/{id}/statement               extrato: saldo inicial, atual, totais e histórico
GET    /people/{id}/transactions            só a lista de transações

GET    /snacks   POST /snacks   PATCH /snacks/{id}   DELETE /snacks/{id}
GET    /operators   POST /operators   DELETE /operators/{id}

POST   /sales                               registra venda (individual ou conjunta) — exige operator_id
GET    /sales?limit=                        vendas recentes
GET    /sales/{id}                          venda + itens
GET    /sales/{id}/allocations              quanto cada participante pagou
POST   /sales/{id}/reverse                  estorna a venda — exige operator_id
POST   /transactions/{id}/reverse           estorna um depósito (recarga errada) — exige operator_id

GET    /reports/dashboard                   KPIs + lanches mais vendidos
GET    /reports/daily?day=YYYY-MM-DD        fechamento do dia
GET    /reports/closing                     encerramento (devolver/oferta + dívida da equipe)

GET    /admin/audit                         confere saldos x histórico
POST   /admin/recompute/{person_id}         recalcula saldo do histórico
POST   /admin/backup                        backup manual
```

## Configuração (variáveis de ambiente, opcionais)

| Variável | Padrão | Descrição |
|---|---|---|
| `CANTINA_DATA_DIR` | `backend/data` | Pasta do banco e backups |
| `CANTINA_BACKUP_INTERVAL` | `900` | Segundos entre backups (0 desliga) |
| `CANTINA_BACKUP_KEEP` | `48` | Quantos backups manter |
| `CANTINA_CORS_ORIGINS` | `*` | Origens liberadas no CORS |
| `CANTINA_SEED` | `0` | `1` cria dados de exemplo se o banco estiver vazio |
```
