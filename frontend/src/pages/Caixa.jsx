import { useEffect, useMemo, useState } from 'react'
import {
  Search, Wallet, Plus, Minus, Coffee, ShoppingCart, CheckCircle2, UserPlus,
  Trash2, Users, PackageOpen, Loader2, Split,
} from 'lucide-react'
import { api } from '../api'
import { brl, toCents, centsToInput } from '../money'
import { useDebounce, splitEqually } from '../hooks'
import { useOperator, useToast } from '../state'
import {
  Button, Card, Input, Field, Badge, EmptyState, Modal,
} from '../components/ui'
import PeoplePicker, { BalancePill } from '../components/PeoplePicker'

export default function Caixa() {
  const { operator } = useOperator()
  const toast = useToast()

  const [term, setTerm] = useState('')
  const debounced = useDebounce(term, 250)
  const [results, setResults] = useState([])
  const [selected, setSelected] = useState(null)
  const [snacks, setSnacks] = useState([])

  const [cart, setCart] = useState([]) // [{snack, qty}]
  const [participants, setParticipants] = useState([]) // [{person, amount}]
  const [creditOpen, setCreditOpen] = useState(false)
  const [addPartOpen, setAddPartOpen] = useState(false)
  const [busy, setBusy] = useState(false)

  // ----- carregar lanches -----
  useEffect(() => {
    api.listSnacks().then(setSnacks).catch((e) => toast.error(e.message))
  }, [])

  // ----- busca -----
  useEffect(() => {
    let alive = true
    api.listPeople({ search: debounced }).then((r) => alive && setResults(r)).catch(() => {})
    return () => { alive = false }
  }, [debounced])

  const cartTotal = useMemo(
    () => cart.reduce((t, i) => t + i.snack.price_cents * i.qty, 0),
    [cart],
  )
  const isJoint = participants.length > 1
  const allocSum = participants.reduce((t, p) => t + (p.amount || 0), 0)
  const remaining = cartTotal - allocSum

  // Mantem a parcela do unico participante sempre igual ao total da venda.
  useEffect(() => {
    if (participants.length === 1) {
      setParticipants((ps) => [{ ...ps[0], amount: cartTotal }])
    }
  }, [cartTotal, participants.length])

  function selectPerson(p) {
    setSelected(p)
    setCart([])
    setParticipants([{ person: p, amount: 0 }])
  }

  async function refreshSelected() {
    if (!selected) return
    try {
      const fresh = await api.getPerson(selected.id)
      setSelected(fresh)
      setParticipants((ps) => ps.map((x) => (x.person.id === fresh.id ? { ...x, person: fresh } : x)))
      api.listPeople({ search: debounced }).then(setResults).catch(() => {})
    } catch { /* ignore */ }
  }

  // ----- carrinho -----
  function addToCart(snack) {
    setCart((c) => {
      const ex = c.find((i) => i.snack.id === snack.id)
      if (ex) return c.map((i) => (i.snack.id === snack.id ? { ...i, qty: i.qty + 1 } : i))
      return [...c, { snack, qty: 1 }]
    })
  }
  function decFromCart(snackId) {
    setCart((c) =>
      c
        .map((i) => (i.snack.id === snackId ? { ...i, qty: i.qty - 1 } : i))
        .filter((i) => i.qty > 0),
    )
  }

  // ----- participantes (compra conjunta) -----
  function equalize(list = participants, total = cartTotal) {
    const shares = splitEqually(total, list.length)
    setParticipants(list.map((p, i) => ({ ...p, amount: shares[i] })))
  }
  function addParticipant(person) {
    if (participants.some((p) => p.person.id === person.id)) {
      toast.error('Essa pessoa já está na compra.')
      return
    }
    const next = [...participants, { person, amount: 0 }]
    equalize(next, cartTotal)
    setAddPartOpen(false)
  }
  function removeParticipant(personId) {
    const next = participants.filter((p) => p.person.id !== personId)
    if (next.length <= 1) setParticipants(next.map((p) => ({ ...p, amount: cartTotal })))
    else equalize(next, cartTotal)
  }
  function setAmount(personId, value) {
    const cents = toCents(value)
    setParticipants((ps) =>
      ps.map((p) => (p.person.id === personId ? { ...p, amount: cents ?? 0 } : p)),
    )
  }

  // validacao: acampante nao pode passar do saldo; staff pode
  function overdrawn(p) {
    return p.person.type === 'camper' && p.amount > p.person.balance_cents
  }
  const anyOverdrawn = participants.some(overdrawn)
  const canCheckout =
    cart.length > 0 && cartTotal > 0 && remaining === 0 && !anyOverdrawn && !busy

  async function checkout() {
    if (!canCheckout) return
    setBusy(true)
    try {
      await api.createSale({
        items: cart.map((i) => ({ snack_id: i.snack.id, qty: i.qty })),
        allocations: participants.map((p) => ({ person_id: p.person.id, amount_cents: p.amount })),
        operator_id: operator.id,
      })
      toast.success(`Venda de ${brl(cartTotal)} registrada!`)
      setCart([])
      await refreshSelected()
      setParticipants((ps) => [ps.find((p) => p.person.id === selected.id) || ps[0]].map((p) => ({ ...p, amount: 0 })))
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
      {/* Coluna 1: busca */}
      <Card className="p-5 lg:col-span-1 h-fit">
        <h2 className="font-bold text-camp-800 mb-3 flex items-center gap-2">
          <Search className="w-5 h-5 text-ember-400" /> Buscar pessoa
        </h2>
        <div className="relative mb-3">
          <Search className="w-5 h-5 text-camp-300 absolute left-3 top-3" />
          <Input
            className="pl-10"
            placeholder="Nome ou quarto..."
            value={term}
            onChange={(e) => setTerm(e.target.value)}
          />
        </div>
        <div className="space-y-1.5 max-h-[60vh] overflow-y-auto">
          {results.map((p) => (
            <button
              key={p.id}
              onClick={() => selectPerson(p)}
              className={`w-full flex items-center justify-between p-3 rounded-xl border transition text-left ${
                selected?.id === p.id
                  ? 'border-camp-500 bg-camp-50'
                  : 'border-sand-200 hover:border-camp-300 hover:bg-sand-50'
              }`}
            >
              <div>
                <div className="font-semibold text-camp-800">{p.name}</div>
                <div className="text-xs text-camp-400 flex items-center gap-1.5">
                  {p.type === 'camper' ? p.room || 'Acampante' : 'Equipe'}
                </div>
              </div>
              <BalancePill person={p} />
            </button>
          ))}
          {results.length === 0 && (
            <p className="text-sm text-camp-400 text-center py-6">Ninguém encontrado.</p>
          )}
        </div>
      </Card>

      {/* Coluna 2-3: PDV */}
      <div className="lg:col-span-2">
        {!selected ? (
          <Card className="h-full">
            <EmptyState
              icon={PackageOpen}
              title="Selecione uma pessoa"
              subtitle="Busque um acampante ou membro da equipe para adicionar créditos ou registrar uma venda."
            />
          </Card>
        ) : (
          <div className="space-y-5">
            {/* Painel da pessoa */}
            <Card className="p-5">
              <div className="flex items-start justify-between gap-4 flex-wrap">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-2xl font-black text-camp-800">{selected.name}</h2>
                    <Badge color={selected.type === 'camper' ? 'camp' : 'ember'}>
                      {selected.type === 'camper' ? 'Acampante' : 'Equipe'}
                    </Badge>
                  </div>
                  <p className="text-sm text-camp-500 mt-0.5">
                    {selected.room ? `${selected.room} • ` : ''}
                    {selected.responsible ? `Resp: ${selected.responsible}` : 'Sem responsável'}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs font-semibold text-camp-400 uppercase">Saldo</p>
                  <div
                    className={`text-3xl font-black ${
                      selected.balance_cents < 0
                        ? 'text-rose-500'
                        : selected.balance_cents === 0
                          ? 'text-camp-400'
                          : 'text-camp-600'
                    }`}
                  >
                    {brl(selected.balance_cents)}
                  </div>
                </div>
              </div>
              <div className="mt-4">
                <Button variant="ember" onClick={() => setCreditOpen(true)}>
                  <Wallet className="w-4 h-4" /> Adicionar crédito
                </Button>
              </div>
            </Card>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {/* Cardápio */}
              <Card className="p-5">
                <h3 className="font-bold text-camp-800 mb-3 flex items-center gap-2">
                  <Coffee className="w-5 h-5 text-ember-400" /> Cardápio
                </h3>
                <div className="space-y-2 max-h-[50vh] overflow-y-auto">
                  {snacks.map((s) => (
                    <button
                      key={s.id}
                      onClick={() => addToCart(s)}
                      className="w-full flex items-center justify-between p-3 rounded-xl bg-sand-50 border border-sand-200 hover:border-ember-300 hover:bg-ember-50 transition text-left"
                    >
                      <div>
                        <div className="font-semibold text-camp-800">{s.name}</div>
                        <div className="text-sm text-ember-500 font-bold">{brl(s.price_cents)}</div>
                      </div>
                      <span className="p-2 bg-ember-100 text-ember-600 rounded-lg">
                        <Plus className="w-4 h-4" />
                      </span>
                    </button>
                  ))}
                  {snacks.length === 0 && (
                    <p className="text-sm text-camp-400 text-center py-6">
                      Nenhum lanche no cardápio. Cadastre em "Lanches".
                    </p>
                  )}
                </div>
              </Card>

              {/* Venda atual */}
              <Card className="p-5 flex flex-col">
                <h3 className="font-bold text-camp-800 mb-3 flex items-center gap-2">
                  <ShoppingCart className="w-5 h-5 text-camp-600" /> Venda atual
                </h3>

                <div className="flex-1 space-y-2 mb-3 max-h-52 overflow-y-auto">
                  {cart.length === 0 ? (
                    <p className="text-sm text-camp-400 text-center py-8">Nenhum lanche selecionado.</p>
                  ) : (
                    cart.map((i) => (
                      <div
                        key={i.snack.id}
                        className="flex items-center justify-between bg-sand-50 p-2.5 rounded-xl border border-sand-200"
                      >
                        <div className="flex-1">
                          <div className="text-sm font-semibold text-camp-800">{i.snack.name}</div>
                          <div className="text-xs text-camp-400">
                            {brl(i.snack.price_cents)} × {i.qty} = {brl(i.snack.price_cents * i.qty)}
                          </div>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <button onClick={() => decFromCart(i.snack.id)} className="p-1 rounded-md text-camp-400 hover:bg-rose-100 hover:text-rose-500">
                            <Minus className="w-4 h-4" />
                          </button>
                          <span className="w-5 text-center font-bold text-camp-800">{i.qty}</span>
                          <button onClick={() => addToCart(i.snack)} className="p-1 rounded-md text-camp-400 hover:bg-camp-100 hover:text-camp-600">
                            <Plus className="w-4 h-4" />
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                {/* Participantes / rateio */}
                <div className="border-t border-sand-200 pt-3">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-bold text-camp-700 flex items-center gap-1.5">
                      <Users className="w-4 h-4" /> Quem paga
                    </span>
                    <div className="flex gap-1">
                      {isJoint && (
                        <Button size="sm" variant="ghost" onClick={() => equalize()}>
                          <Split className="w-3.5 h-3.5" /> Dividir igual
                        </Button>
                      )}
                      <Button size="sm" variant="outline" onClick={() => setAddPartOpen(true)}>
                        <UserPlus className="w-3.5 h-3.5" /> Adicionar
                      </Button>
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    {participants.map((p) => (
                      <div
                        key={p.person.id}
                        className={`flex items-center gap-2 p-2 rounded-xl border ${
                          overdrawn(p) ? 'border-rose-300 bg-rose-50' : 'border-sand-200 bg-white'
                        }`}
                      >
                        <div className="flex-1 min-w-0">
                          <div className="text-sm font-semibold text-camp-800 truncate">{p.person.name}</div>
                          <div className="text-xs text-camp-400">Saldo: {brl(p.person.balance_cents)}</div>
                        </div>
                        {isJoint ? (
                          <div className="flex items-center gap-1.5">
                            <span className="text-camp-400 text-sm">R$</span>
                            <input
                              type="number"
                              step="0.01"
                              min="0"
                              value={centsToInput(p.amount)}
                              onChange={(e) => setAmount(p.person.id, e.target.value)}
                              className="w-20 px-2 py-1.5 rounded-lg border border-sand-300 text-right text-sm focus:outline-none focus:ring-2 focus:ring-camp-400"
                            />
                            {participants.length > 1 && (
                              <button onClick={() => removeParticipant(p.person.id)} className="p-1 text-camp-300 hover:text-rose-500">
                                <Trash2 className="w-4 h-4" />
                              </button>
                            )}
                          </div>
                        ) : (
                          <span className="font-bold text-camp-700">{brl(cartTotal)}</span>
                        )}
                      </div>
                    ))}
                  </div>

                  {isJoint && remaining !== 0 && (
                    <p className={`text-xs mt-2 font-semibold ${remaining > 0 ? 'text-ember-600' : 'text-rose-500'}`}>
                      {remaining > 0
                        ? `Faltam ${brl(remaining)} para fechar o total.`
                        : `Passou ${brl(-remaining)} do total.`}
                    </p>
                  )}
                  {anyOverdrawn && (
                    <p className="text-xs mt-2 font-semibold text-rose-500">
                      Algum acampante não tem saldo suficiente para a parcela.
                    </p>
                  )}
                </div>

                {/* Total + finalizar */}
                <div className="border-t border-sand-200 pt-3 mt-3">
                  <div className="flex items-center justify-between mb-3">
                    <span className="font-semibold text-camp-600">Total da venda</span>
                    <span className="text-2xl font-black text-camp-800">{brl(cartTotal)}</span>
                  </div>
                  <Button className="w-full" size="lg" disabled={!canCheckout} onClick={checkout}>
                    {busy ? (
                      <Loader2 className="w-5 h-5 animate-spin" />
                    ) : (
                      <>Finalizar venda <CheckCircle2 className="w-5 h-5" /></>
                    )}
                  </Button>
                </div>
              </Card>
            </div>
          </div>
        )}
      </div>

      {/* Modais */}
      <CreditModal
        open={creditOpen}
        person={selected}
        onClose={() => setCreditOpen(false)}
        onDone={refreshSelected}
      />
      <Modal open={addPartOpen} onClose={() => setAddPartOpen(false)} title="Adicionar à compra conjunta">
        <p className="text-sm text-camp-500 mb-4">
          Escolha outra pessoa para dividir esta compra. Você define quanto cada um paga.
        </p>
        <PeoplePicker
          autoFocus
          exclude={participants.map((p) => p.person.id)}
          onPick={addParticipant}
        />
      </Modal>
    </div>
  )
}

function CreditModal({ open, person, onClose, onDone }) {
  const { operator } = useOperator()
  const toast = useToast()
  const [value, setValue] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => { if (open) setValue('') }, [open])
  if (!person) return null

  async function submit(e) {
    e.preventDefault()
    const cents = toCents(value)
    if (!cents || cents <= 0) return toast.error('Informe um valor válido.')
    setBusy(true)
    try {
      await api.addCredit(person.id, { amount_cents: cents, operator_id: operator.id })
      toast.success(`Crédito de ${brl(cents)} adicionado!`)
      onClose()
      onDone?.()
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title={`Adicionar crédito • ${person.name}`} maxWidth="max-w-sm">
      <form onSubmit={submit}>
        {person.type === 'staff' && (
          <p className="text-sm text-camp-500 mb-3">
            Para a equipe, o crédito serve como acerto/pagamento da conta.
          </p>
        )}
        <Field label="Valor (R$)">
          <Input
            autoFocus
            type="number"
            step="0.01"
            min="0"
            placeholder="Ex: 50,00"
            value={value}
            onChange={(e) => setValue(e.target.value)}
          />
        </Field>
        <Button type="submit" variant="ember" className="w-full mt-5" disabled={busy}>
          {busy ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Confirmar crédito'}
        </Button>
      </form>
    </Modal>
  )
}
