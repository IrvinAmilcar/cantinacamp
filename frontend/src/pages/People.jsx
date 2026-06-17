import { useEffect, useState } from 'react'
import {
  UserPlus, Search, Users, HardHat, Loader2, Wallet, TrendingDown, TrendingUp,
  RotateCcw, ArrowRight, Gift, HandCoins, FileSpreadsheet,
} from 'lucide-react'
import { api } from '../api'
import { brl, toCents, centsToInput } from '../money'
import { useDebounce } from '../hooks'
import { useOperator, useToast } from '../state'
import { Button, Card, Input, Field, Badge, EmptyState, Modal, Spinner } from '../components/ui'
import ImportCampers from '../components/ImportCampers'

// type: 'camper' | 'staff'
export default function People({ type }) {
  const isCamper = type === 'camper'
  const toast = useToast()
  const [term, setTerm] = useState('')
  const debounced = useDebounce(term, 250)
  const [list, setList] = useState(null)
  const [newOpen, setNewOpen] = useState(false)
  const [importOpen, setImportOpen] = useState(false)
  const [openId, setOpenId] = useState(null)

  async function load() {
    try {
      setList(await api.listPeople({ type, search: debounced }))
    } catch (e) {
      toast.error(e.message)
    }
  }
  useEffect(() => { load() }, [type, debounced])

  const title = isCamper ? 'Acampantes' : 'Equipe'
  const Icon = isCamper ? Users : HardHat

  return (
    <div>
      <div className="flex items-center justify-between mb-5 flex-wrap gap-3">
        <h1 className="text-2xl font-black text-camp-800 flex items-center gap-2">
          <Icon className="w-6 h-6 text-ember-400" /> {title}
        </h1>
        <div className="flex gap-2">
          {isCamper && (
            <Button variant="outline" onClick={() => setImportOpen(true)}>
              <FileSpreadsheet className="w-4 h-4" /> Importar
            </Button>
          )}
          <Button onClick={() => setNewOpen(true)}>
            <UserPlus className="w-4 h-4" /> {isCamper ? 'Novo acampante' : 'Novo membro'}
          </Button>
        </div>
      </div>

      <Card className="p-5">
        <div className="relative mb-4 max-w-md">
          <Search className="w-5 h-5 text-camp-300 absolute left-3 top-3" />
          <Input className="pl-10" placeholder="Buscar por nome ou quarto..." value={term} onChange={(e) => setTerm(e.target.value)} />
        </div>

        {list === null ? (
          <div className="flex justify-center py-12"><Spinner className="w-7 h-7 text-camp-400" /></div>
        ) : list.length === 0 ? (
          <EmptyState icon={Icon} title="Ninguém aqui ainda" subtitle={`Cadastre o primeiro registro de ${title.toLowerCase()}.`} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="text-left text-xs font-bold text-camp-400 uppercase border-b border-sand-200">
                  <th className="py-2 px-2">Nome</th>
                  <th className="py-2 px-2 hidden sm:table-cell">{isCamper ? 'Quarto / Responsável' : 'Função'}</th>
                  <th className="py-2 px-2 text-right">Saldo</th>
                  <th className="py-2 px-2"></th>
                </tr>
              </thead>
              <tbody>
                {list.map((p) => (
                  <tr
                    key={p.id}
                    onClick={() => setOpenId(p.id)}
                    className="border-b border-sand-100 last:border-0 hover:bg-sand-50 cursor-pointer"
                  >
                    <td className="py-3 px-2">
                      <div className="font-semibold text-camp-800">{p.name}</div>
                      {isCamper && <div className="text-xs text-camp-400 sm:hidden">{p.room}</div>}
                    </td>
                    <td className="py-3 px-2 hidden sm:table-cell text-sm text-camp-500">
                      {isCamper ? (
                        <>
                          <div>{p.room || '—'}</div>
                          <div className="text-xs text-camp-400">{p.responsible}</div>
                        </>
                      ) : (
                        p.room || '—'
                      )}
                    </td>
                    <td className="py-3 px-2 text-right">
                      <span className={`font-bold ${p.balance_cents < 0 ? 'text-rose-500' : p.balance_cents === 0 ? 'text-camp-400' : 'text-camp-700'}`}>
                        {brl(p.balance_cents)}
                      </span>
                    </td>
                    <td className="py-3 px-2 text-right">
                      <ArrowRight className="w-4 h-4 text-camp-300 inline" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <NewPersonModal type={type} open={newOpen} onClose={() => setNewOpen(false)} onDone={load} />
      {isCamper && (
        <ImportCampers open={importOpen} onClose={() => setImportOpen(false)} onDone={load} />
      )}
      <StatementModal personId={openId} onClose={() => setOpenId(null)} onChanged={load} />
    </div>
  )
}

function NewPersonModal({ type, open, onClose, onDone }) {
  const isCamper = type === 'camper'
  const { operator } = useOperator()
  const toast = useToast()
  const [form, setForm] = useState({ name: '', room: '', responsible: '', initial: '' })
  const [busy, setBusy] = useState(false)

  useEffect(() => { if (open) setForm({ name: '', room: '', responsible: '', initial: '' }) }, [open])

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  async function submit(e) {
    e.preventDefault()
    if (!form.name.trim()) return toast.error('Informe o nome.')
    if (isCamper && !form.responsible.trim()) return toast.error('Acampante exige um responsável (pai/mãe).')
    setBusy(true)
    try {
      const data = { type, name: form.name.trim() }
      if (isCamper) {
        data.room = form.room.trim()
        data.responsible = form.responsible.trim()
        const cents = toCents(form.initial)
        if (cents && cents > 0) {
          data.initial_balance_cents = cents
          data.operator_id = operator.id
        }
      } else {
        data.room = form.room.trim() // função (opcional)
      }
      await api.createPerson(data)
      toast.success(`${isCamper ? 'Acampante' : 'Membro'} cadastrado!`)
      onClose()
      onDone?.()
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title={isCamper ? 'Novo acampante' : 'Novo membro da equipe'}>
      <form onSubmit={submit} className="space-y-4">
        <Field label="Nome completo">
          <Input autoFocus value={form.name} onChange={set('name')} placeholder="Ex: João Silva" />
        </Field>
        {isCamper ? (
          <>
            <Field label="Quarto / Equipe">
              <Input value={form.room} onChange={set('room')} placeholder="Ex: Quarto 1 - Leões" />
            </Field>
            <Field label="Responsável (pai/mãe)" hint="Obrigatório para acampantes.">
              <Input value={form.responsible} onChange={set('responsible')} placeholder="Ex: Carlos e Ana Silva" />
            </Field>
            <Field label="Saldo inicial (R$)" hint="Valor pré-pago no cadastro. Pode deixar vazio.">
              <Input type="number" step="0.01" min="0" value={form.initial} onChange={set('initial')} placeholder="Ex: 50,00" />
            </Field>
          </>
        ) : (
          <>
            <Field label="Função (opcional)">
              <Input value={form.room} onChange={set('room')} placeholder="Ex: Cozinha" />
            </Field>
            <p className="text-sm text-camp-500 bg-sand-100 rounded-xl p-3">
              A equipe começa com saldo R$ 0,00 e pode ficar negativa (compra fiado), acertando a conta no fim do acampamento.
            </p>
          </>
        )}
        <Button type="submit" className="w-full" disabled={busy}>
          {busy ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Cadastrar'}
        </Button>
      </form>
    </Modal>
  )
}

const TX_META = {
  deposit: { label: 'Crédito', color: 'text-camp-600', icon: TrendingUp },
  purchase: { label: 'Compra', color: 'text-rose-500', icon: TrendingDown },
  reversal: { label: 'Estorno', color: 'text-ember-500', icon: RotateCcw },
}

function StatementModal({ personId, onClose, onChanged }) {
  const toast = useToast()
  const [data, setData] = useState(null)

  async function load() {
    if (!personId) return
    setData(null)
    try {
      setData(await api.getStatement(personId))
    } catch (e) {
      toast.error(e.message)
      onClose()
    }
  }
  useEffect(() => { load() }, [personId])

  async function changeDisposition(value) {
    try {
      await api.setDisposition(personId, value)
      toast.success('Destino do saldo atualizado.')
      load()
      onChanged?.()
    } catch (e) {
      toast.error(e.message)
    }
  }

  const p = data?.person
  const isCamper = p?.type === 'camper'

  return (
    <Modal open={!!personId} onClose={onClose} title={p ? p.name : 'Extrato'} maxWidth="max-w-2xl">
      {!data ? (
        <div className="flex justify-center py-10"><Spinner className="w-7 h-7 text-camp-400" /></div>
      ) : (
        <div>
          <div className="flex items-center gap-2 mb-4">
            <Badge color={isCamper ? 'camp' : 'ember'}>{isCamper ? 'Acampante' : 'Equipe'}</Badge>
            {p.room && <span className="text-sm text-camp-500">{p.room}</span>}
            {p.responsible && <span className="text-sm text-camp-400">• Resp: {p.responsible}</span>}
          </div>

          {/* KPIs */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5">
            <Kpi label="Saldo inicial" value={brl(data.initial_balance_cents)} />
            <Kpi
              label="Saldo atual"
              value={brl(data.current_balance_cents)}
              accent={data.current_balance_cents < 0 ? 'rose' : 'camp'}
            />
            <Kpi label="Total creditado" value={brl(data.total_deposits_cents)} />
            <Kpi label="Total gasto" value={brl(data.total_spent_cents)} />
          </div>

          {/* Destino do saldo (acampante) */}
          {isCamper && (
            <div className="bg-sand-100 rounded-xl p-3 mb-5">
              <p className="text-sm font-semibold text-camp-700 mb-2">Destino do saldo no fim do acampamento</p>
              <div className="flex gap-2 flex-wrap">
                <DispChip active={!p.final_disposition} onClick={() => changeDisposition(null)} icon={null} label="Indefinido" />
                <DispChip active={p.final_disposition === 'refund'} onClick={() => changeDisposition('refund')} icon={HandCoins} label="Devolver" />
                <DispChip active={p.final_disposition === 'offering'} onClick={() => changeDisposition('offering')} icon={Gift} label="Oferta" />
              </div>
            </div>
          )}

          {/* Histórico */}
          <p className="text-sm font-bold text-camp-700 mb-2">Histórico</p>
          <div className="space-y-1.5 max-h-72 overflow-y-auto">
            {data.transactions.length === 0 && (
              <p className="text-sm text-camp-400 text-center py-6">Nenhuma movimentação ainda.</p>
            )}
            {data.transactions.map((t) => {
              const meta = TX_META[t.type] || TX_META.purchase
              const TxIcon = meta.icon
              return (
                <div key={t.id} className="flex items-center justify-between p-2.5 rounded-xl bg-white border border-sand-200">
                  <div className="flex items-center gap-2.5">
                    <span className={`p-1.5 rounded-lg bg-sand-100 ${meta.color}`}><TxIcon className="w-4 h-4" /></span>
                    <div>
                      <div className="text-sm font-semibold text-camp-800">{meta.label}</div>
                      <div className="text-xs text-camp-400">
                        {new Date(t.created_at).toLocaleString('pt-BR')}{t.note ? ` • ${t.note}` : ''}
                      </div>
                    </div>
                  </div>
                  <span className={`font-bold ${t.amount_cents < 0 ? 'text-rose-500' : 'text-camp-600'}`}>
                    {t.amount_cents > 0 ? '+' : ''}{brl(t.amount_cents)}
                  </span>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </Modal>
  )
}

function Kpi({ label, value, accent = 'slate' }) {
  const color = accent === 'rose' ? 'text-rose-500' : accent === 'camp' ? 'text-camp-700' : 'text-camp-800'
  return (
    <div className="bg-white border border-sand-200 rounded-xl p-3">
      <div className="text-xs text-camp-400 font-semibold">{label}</div>
      <div className={`text-lg font-black ${color}`}>{value}</div>
    </div>
  )
}

function DispChip({ active, onClick, icon: Icon, label }) {
  return (
    <button
      onClick={onClick}
      className={`px-3 py-1.5 rounded-lg text-sm font-semibold flex items-center gap-1.5 transition ${
        active ? 'bg-camp-600 text-white' : 'bg-white border border-sand-300 text-camp-600 hover:bg-sand-50'
      }`}
    >
      {Icon && <Icon className="w-4 h-4" />} {label}
    </button>
  )
}
