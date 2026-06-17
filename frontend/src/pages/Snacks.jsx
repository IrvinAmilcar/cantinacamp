import { useEffect, useState } from 'react'
import { Coffee, Plus, Loader2, Trash2, Pencil, Check, X } from 'lucide-react'
import { api } from '../api'
import { brl, toCents, centsToInput } from '../money'
import { useToast } from '../state'
import { Button, Card, Input, Field, EmptyState, Spinner } from '../components/ui'

export default function Snacks() {
  const toast = useToast()
  const [list, setList] = useState(null)
  const [form, setForm] = useState({ name: '', price: '' })
  const [busy, setBusy] = useState(false)
  const [editId, setEditId] = useState(null)
  const [editVal, setEditVal] = useState({ name: '', price: '' })

  async function load() {
    try {
      setList(await api.listSnacks())
    } catch (e) {
      toast.error(e.message)
    }
  }
  useEffect(() => { load() }, [])

  async function add(e) {
    e.preventDefault()
    const cents = toCents(form.price)
    if (!form.name.trim()) return toast.error('Informe o nome do lanche.')
    if (cents === null || cents < 0) return toast.error('Informe um preço válido.')
    setBusy(true)
    try {
      await api.createSnack({ name: form.name.trim(), price_cents: cents })
      setForm({ name: '', price: '' })
      toast.success('Lanche cadastrado!')
      load()
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusy(false)
    }
  }

  function startEdit(s) {
    setEditId(s.id)
    setEditVal({ name: s.name, price: centsToInput(s.price_cents) })
  }

  async function saveEdit(id) {
    const cents = toCents(editVal.price)
    if (!editVal.name.trim() || cents === null) return toast.error('Dados inválidos.')
    try {
      await api.updateSnack(id, { name: editVal.name.trim(), price_cents: cents })
      setEditId(null)
      toast.success('Lanche atualizado.')
      load()
    } catch (e) {
      toast.error(e.message)
    }
  }

  async function remove(s) {
    try {
      await api.deleteSnack(s.id)
      toast.success('Lanche removido do cardápio.')
      load()
    } catch (e) {
      toast.error(e.message)
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-black text-camp-800 flex items-center gap-2 mb-5">
        <Coffee className="w-6 h-6 text-ember-400" /> Cardápio
      </h1>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <Card className="p-5 h-fit">
          <h3 className="font-bold text-camp-800 mb-4 flex items-center gap-2">
            <Plus className="w-5 h-5 text-ember-400" /> Adicionar lanche
          </h3>
          <form onSubmit={add} className="space-y-4">
            <Field label="Nome do lanche">
              <Input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} placeholder="Ex: Coxinha" />
            </Field>
            <Field label="Preço (R$)">
              <Input type="number" step="0.01" min="0" value={form.price} onChange={(e) => setForm((f) => ({ ...f, price: e.target.value }))} placeholder="Ex: 5,00" />
            </Field>
            <Button type="submit" variant="ember" className="w-full" disabled={busy}>
              {busy ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Salvar lanche'}
            </Button>
          </form>
        </Card>

        <Card className="p-5 md:col-span-2">
          {list === null ? (
            <div className="flex justify-center py-12"><Spinner className="w-7 h-7 text-camp-400" /></div>
          ) : list.length === 0 ? (
            <EmptyState icon={Coffee} title="Cardápio vazio" subtitle="Adicione os lanches e bebidas que serão vendidos na cantina." />
          ) : (
            <div className="space-y-2">
              {list.map((s) => (
                <div key={s.id} className="flex items-center justify-between p-3 rounded-xl bg-sand-50 border border-sand-200">
                  {editId === s.id ? (
                    <div className="flex items-center gap-2 flex-1">
                      <Input value={editVal.name} onChange={(e) => setEditVal((v) => ({ ...v, name: e.target.value }))} className="flex-1" />
                      <Input type="number" step="0.01" value={editVal.price} onChange={(e) => setEditVal((v) => ({ ...v, price: e.target.value }))} className="w-28" />
                      <Button size="sm" onClick={() => saveEdit(s.id)}><Check className="w-4 h-4" /></Button>
                      <Button size="sm" variant="ghost" onClick={() => setEditId(null)}><X className="w-4 h-4" /></Button>
                    </div>
                  ) : (
                    <>
                      <div>
                        <div className="font-semibold text-camp-800">{s.name}</div>
                        <div className="text-sm text-ember-500 font-bold">{brl(s.price_cents)}</div>
                      </div>
                      <div className="flex items-center gap-1">
                        <button onClick={() => startEdit(s)} className="p-2 rounded-lg text-camp-400 hover:bg-sand-200 hover:text-camp-600"><Pencil className="w-4 h-4" /></button>
                        <button onClick={() => remove(s)} className="p-2 rounded-lg text-rose-400 hover:bg-rose-50 hover:text-rose-600"><Trash2 className="w-4 h-4" /></button>
                      </div>
                    </>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
