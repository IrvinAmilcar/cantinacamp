# CantinaCamp — Frontend (React + Vite + Tailwind)

Interface da cantina, com tema de acampamento. Consome a API do `backend/`.

## Rodar em desenvolvimento

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173 (recarrega ao salvar)
```

O backend precisa estar rodando (`iniciar_backend.bat` ou uvicorn na porta 8000).
Em dev, o front chama a API em `http://<host>:8000` automaticamente.

## Build (produção / plug & play)

```bash
npm run build    # gera frontend/dist
```

O `backend` serve a pasta `dist` automaticamente na porta 8000 — por isso o
`iniciar.bat` da raiz entrega interface + API num servidor só.

## Organização

```
src/
├─ main.jsx              ponto de entrada (providers de operador + toasts)
├─ App.jsx              shell: onboarding ou layout + abas
├─ api.js               cliente da API (centavos)
├─ money.js             brl() e conversões reais <-> centavos
├─ state.jsx           operador atual (localStorage) + toasts
├─ hooks.js            useDebounce, splitEqually
├─ hooks.js             useDebounce, splitEqually
├─ components/
│  ├─ ui.jsx            Card, Button, Input, Modal, Badge, etc.
│  ├─ Onboarding.jsx    "Informe seu nome" / "Quem está operando" (último em destaque)
│  ├─ Layout.jsx        navegação + menu de operador (gerenciar operadores)
│  ├─ PeoplePicker.jsx  busca de pessoas reutilizável
│  └─ ImportCampers.jsx importação de acampantes via CSV/planilha
└─ pages/
   ├─ Caixa.jsx         PDV: busca, crédito, carrinho e compra conjunta
   ├─ People.jsx        Acampantes / Equipe + extrato individual + importar
   ├─ Snacks.jsx        cardápio
   ├─ Dashboard.jsx     KPIs + mais vendidos + últimas vendas
   └─ Closing.jsx       encerramento (devolver/oferta + dívida) + export PDF
```

## Detalhe importante

A API troca **centavos** (inteiro). A conversão para `R$ X,XX` acontece só na
exibição (`money.js`). Nunca enviamos float de dinheiro pela rede.

Para apontar para outro endereço de API, defina `VITE_API_URL` no build.
