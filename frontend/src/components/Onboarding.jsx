import { useEffect, useState } from 'react'
import { Tent, UserPlus, ArrowRight, Plus, Loader2 } from 'lucide-react'
import { api } from '../api'
import { useOperator, useToast } from '../state'
import { Button, Card, Input, Spinner } from './ui'

// Tela de abertura: decide entre "1a inicializacao" e "quem esta operando".
export default function Onboarding() {
  const { select, lastOperator } = useOperator()
  const toast = useToast()
  const [loading, setLoading] = useState(true)
  const [setup, setSetup] = useState(null)
  const [operators, setOperators] = useState([])
  const [name, setName] = useState('')
  const [adding, setAdding] = useState(false)
  const [showAdd, setShowAdd] = useState(false)
  const [busy, setBusy] = useState(false)

  async function load() {
    setLoading(true)
    try {
      const s = await api.getSetup()
      setSetup(s)
      if (!s.needs_setup) setOperators(await api.listOperators())
    } catch (e) {
      toast.error(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function createAndEnter(e) {
    e?.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) return
    setBusy(true)
    try {
      const op = await api.createOperator(trimmed)
      toast.success(`Bem-vindo(a), ${op.name}!`)
      select(op)
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spinner className="w-8 h-8 text-camp-500" />
      </div>
    )
  }

  const firstRun = setup?.needs_setup
  const showNameForm = firstRun || adding

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-20 h-20 rounded-3xl bg-camp-600 text-white shadow-lg mb-4">
            <Tent className="w-10 h-10" />
          </div>
          <h1 className="text-3xl font-black text-camp-800 tracking-tight">
            Cantina<span className="text-ember-400">Camp</span>
          </h1>
          <p className="text-camp-500 mt-1">Carteira digital do acampamento 🏕️</p>
        </div>

        <Card className="p-6 sm:p-8 animate-pop">
          {showNameForm ? (
            <form onSubmit={createAndEnter}>
              <div className="flex items-center gap-2 mb-1 text-camp-800">
                <UserPlus className="w-5 h-5 text-ember-400" />
                <h2 className="text-lg font-bold">
                  {firstRun ? 'Informe seu nome' : 'Cadastrar novo operador'}
                </h2>
              </div>
              <p className="text-sm text-camp-500 mb-5">
                {firstRun
                  ? 'Você é o primeiro a abrir o sistema. Esse nome ficará registrado em cada lançamento que você fizer.'
                  : 'Seu nome ainda não está na lista? Cadastre-se para operar o caixa.'}
              </p>
              <Input
                autoFocus
                placeholder="Ex: Tio Marcos"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
              <Button type="submit" size="lg" className="w-full mt-5" disabled={busy || !name.trim()}>
                {busy ? <Loader2 className="w-5 h-5 animate-spin" /> : <>Entrar <ArrowRight className="w-5 h-5" /></>}
              </Button>
              {!firstRun && (
                <button
                  type="button"
                  onClick={() => { setAdding(false); setName('') }}
                  className="w-full text-center text-sm text-camp-500 hover:text-camp-700 mt-4"
                >
                  ← Voltar para a lista
                </button>
              )}
            </form>
          ) : (
            <div>
              <h2 className="text-lg font-bold text-camp-800 mb-1">Quem está operando?</h2>
              <p className="text-sm text-camp-500 mb-5">Selecione seu nome para começar.</p>
              <div className="space-y-2 max-h-72 overflow-y-auto">
                {[...operators]
                  .sort((a, b) =>
                    a.id === lastOperator?.id ? -1 : b.id === lastOperator?.id ? 1 : 0,
                  )
                  .map((op) => {
                    const isLast = op.id === lastOperator?.id
                    return (
                      <button
                        key={op.id}
                        onClick={() => { select(op); toast.success(`Operando como ${op.name}`) }}
                        className={`w-full flex items-center justify-between p-3.5 rounded-xl border transition group text-left ${
                          isLast
                            ? 'border-camp-500 bg-camp-50 ring-1 ring-camp-200'
                            : 'border-sand-200 hover:border-camp-400 hover:bg-camp-50'
                        }`}
                      >
                        <span className="font-semibold text-camp-800 flex items-center gap-2">
                          {op.name}
                          {isLast && (
                            <span className="text-xs font-bold text-ember-500 bg-ember-100 px-2 py-0.5 rounded-full">
                              último
                            </span>
                          )}
                        </span>
                        <ArrowRight className="w-4 h-4 text-camp-300 group-hover:text-camp-600" />
                      </button>
                    )
                  })}
                {operators.length === 0 && (
                  <p className="text-sm text-camp-400 text-center py-4">Nenhum operador cadastrado.</p>
                )}
              </div>
              <Button
                variant="outline"
                className="w-full mt-4"
                onClick={() => setAdding(true)}
              >
                <Plus className="w-4 h-4" /> Meu nome não está aqui
              </Button>
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
