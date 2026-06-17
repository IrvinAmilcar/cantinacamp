# CantinaCamp 🏕️🍔

Sistema de gestão da cantina de um acampamento de jovens — estilo **Carteira
Digital + PDV**. Substitui as antigas "cartelas de papel" (que os jovens
perdiam) por um saldo digital controlado pelo responsável da cantina.

Funciona **offline, em rede local** (sem internet), com banco **SQLite** em
arquivo. Pensado para ser **plug & play** para usuário não técnico.

---

## 1. O problema

Antes, os acampantes compravam cartelas de papel (R$ 25 / R$ 50) e a cada compra
os blocos eram riscados. As cartelas se perdiam com frequência — e com elas, o
único registro de saldo. O CantinaCamp resolve isso: o acampante não carrega
nada, só informa o nome; o saldo vive no sistema.

## 2. Como funciona (regras de negócio)

Existem **dois tipos de pessoa**:

| | **Acampante** (`camper`) | **Equipe** (`staff`) |
|---|---|---|
| Saldo inicial | Pré-pago (pais pagam PIX → igreja) | Sempre R$ 0,00 |
| Responsável | **Obrigatório** (pai/mãe) | Não exigido |
| Pode ficar negativo? | ❌ Nunca (compra é bloqueada) | ✅ Sim (compra fiado) |
| Ajuste manual de saldo | Só **aumenta** (recarga) | Recarga = acerto da dívida |
| Fim do acampamento | Saldo restante → **devolver** ou **oferta** | **Paga** a dívida à igreja |

Regras transversais:

- **Compra conjunta:** uma venda pode ser dividida entre vários participantes; o
  valor debitado de cada um é ajustado manualmente (ex.: um paga R$ 1, outro
  paga R$ 9 de uma compra de R$ 10). A soma das parcelas tem que bater com o
  total, e se **qualquer acampante** do grupo ficar negativo, a venda inteira é
  recusada (operação atômica).
- **Histórico imutável:** transações nunca são editadas ou apagadas. Correções
  são **estornos** (novas transações reversas). O **saldo é sempre a soma do
  histórico** da pessoa.
- **Operador (admin):** todo mundo que opera o caixa é admin (pode fazer tudo).
  Ao abrir o app, o sistema pergunta **"quem está operando?"**; cada lançamento
  (venda, recarga, estorno) registra quem o fez.
- **Encerramento:** relatório final com o saldo restante de cada acampante (marca
  devolver/oferta) e a dívida de cada membro da equipe. Exporta em **PDF**.

## 3. Funcionalidades

- **Caixa (PDV):** busca de pessoa (nome/quarto), painel com saldo em tempo real,
  adicionar crédito, carrinho de lanches e **compra conjunta** com rateio manual.
- **Acampantes / Equipe:** cadastro, listagem e **extrato individual** (saldo
  inicial, saldo atual, totais e histórico completo). **Importação via CSV/planilha**
  com pré-visualização.
- **Lanches:** cardápio com adicionar/editar/remover (preço congelado na venda).
- **Painel:** KPIs (créditos recebidos, consumido, saldo retido, dívida da
  equipe), lanches mais vendidos e últimas vendas.
- **Encerramento:** resumo de devolução/oferta + dívidas, com **exportar PDF** e
  imprimir.

## 4. Arquitetura

```
┌─────────────────────────────┐         ┌──────────────────────────────┐
│   Navegador (quiosque)      │  HTTP   │   Servidor (PC da cantina)   │
│   React SPA (interface)     │ ◄─────► │   FastAPI (porta 8000)       │
│   - exibe R$ X,XX           │  JSON   │   - serve a SPA buildada     │
│   - operador no localStorage│ (centavos)  - API REST               │
└─────────────────────────────┘         │   - SQLite (arquivo, WAL)    │
   Outros quiosques na mesma             │   - backup automático        │
   rede abrem http://IP:8000             └──────────────────────────────┘
```

- **Um único servidor** (porta 8000) entrega **interface + API** → sem CORS, e os
  outros quiosques só abrem `http://IP-do-PC:8000`.
- **Dinheiro em centavos inteiros** em todo o backend e na API (zero erro de
  float). A conversão para `R$ X,XX` acontece só na exibição (frontend).
- **SQLite em modo WAL + `BEGIN IMMEDIATE`** (escrita serializada): dois quiosques
  ao mesmo tempo não corrompem saldo nem permitem saldo negativo por corrida.
- **Saldo = cache reconstruível.** `Person.balance_cents` é só um cache,
  atualizado na mesma transação SQL da movimentação; pode ser recalculado do
  histórico a qualquer momento (`GET /admin/audit`).
- **Backup automático** do `.db` a cada 15 min em `backend/data/backups/`.

**Stack:** React + Vite + Tailwind (frontend) · Python + FastAPI + SQLAlchemy 2.0
+ Pydantic v2 (backend) · SQLite (banco).

## 5. Como usar (plug & play)

Dê **duplo clique em `iniciar.bat`**.

- Na primeira vez ele prepara tudo sozinho (precisa de internet **só nessa vez**;
  exige **Python 3.11+** e **Node.js 18+** instalados).
- Depois abre o navegador em **http://localhost:8000**.
- Outros quiosques na mesma rede Wi-Fi acessam pelo **IP deste PC**
  (ex: `http://192.168.0.10:8000` — descubra com `ipconfig`).

> Se o duplo clique abrir o `.bat` no editor em vez de executar, rode pelo
> terminal: `\.iniciar.bat` — ou ajuste a associação do `.bat` para o
> "Windows Command Processor".

## 6. Estrutura do projeto

```
cantinacamp/
├─ iniciar.bat           inicia tudo (build do front se preciso + servidor)
├─ iniciar_backend.bat   só a API (uso técnico / desenvolvimento)
├─ testar_demo.bat       roda uma demonstração em reais (banco temporário)
├─ context.md            handoff técnico para continuar o projeto
├─ backend/              FastAPI + SQLAlchemy + SQLite  (ver backend/README.md)
│  ├─ app/               models, schemas, services, routers, reports, backup
│  ├─ tests/             pytest (regras críticas)
│  ├─ demo.py            cenário de demonstração ponta a ponta
│  └─ data/              banco + backups (gerado em runtime, fora do Git)
└─ frontend/             React + Vite + Tailwind  (ver frontend/README.md)
   ├─ src/pages/         Caixa, People, Snacks, Dashboard, Closing
   ├─ src/components/    UI, Onboarding, Layout, PeoplePicker, ImportCampers
   └─ dist/              build (gerado, fora do Git)
```

## 7. Desenvolvimento e testes

```bash
# Backend (API em http://localhost:8000)
cd backend
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
.venv/Scripts/python -m pytest        # testes das regras de negócio

# Frontend (dev em http://localhost:5173, recarrega ao salvar)
cd frontend
npm run dev
```

Para detalhes de cada parte: [backend/README.md](backend/README.md) ·
[frontend/README.md](frontend/README.md). Para continuar o desenvolvimento (ou
para outro agente de IA assumir): [context.md](context.md).
