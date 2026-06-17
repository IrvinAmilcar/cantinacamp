import { useEffect, useRef, useState } from 'react'
import {
  Tent, ShoppingCart, Users, HardHat, Coffee, PieChart, FlagTriangleRight,
  ChevronDown, LogOut, UserCog, Plus, Trash2,
} from 'lucide-react'
import { api } from '../api'
import { useOperator, useToast } from '../state'
import { Button, Input, Modal } from './ui'

const NAV = [
  { id: 'caixa', label: 'Caixa', icon: ShoppingCart },
  { id: 'acampantes', label: 'Acampantes', icon: Users },
  { id: 'equipe', label: 'Equipe', icon: HardHat },
  { id: 'lanches', label: 'Lanches', icon: Coffee },
  { id: 'dashboard', label: 'Painel', icon: PieChart },
  { id: 'encerramento', label: 'Encerramento', icon: FlagTriangleRight },
]

export default function Layout({ active, onNavigate, children }) {
  const { operator, clear } = useOperator()
  const [menuOpen, setMenuOpen] = useState(false)
  const [manageOpen, setManageOpen] = useState(false)
  const menuRef = useRef(null)

  useEffect(() => {
    function onClick(e) {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-camp-700 text-white shadow-md sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex items-center justify-between h-16 gap-4">
            {/* Logo */}
            <div className="flex items-center gap-2 shrink-0">
              <div className="bg-ember-400 p-1.5 rounded-xl">
                <Tent className="w-6 h-6 text-white" />
              </div>
              <span className="font-black text-xl tracking-tight hidden sm:block">
                Cantina<span className="text-ember-300">Camp</span>
              </span>
            </div>

            {/* Nav */}
            <nav className="flex items-center gap-1 overflow-x-auto">
              {NAV.map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  onClick={() => onNavigate(id)}
                  className={`px-3 py-2 rounded-lg text-sm font-semibold flex items-center gap-2 whitespace-nowrap transition-colors ${
                    active === id
                      ? 'bg-camp-900 text-white'
                      : 'text-camp-100 hover:bg-camp-600'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span className="hidden md:inline">{label}</span>
                </button>
              ))}
            </nav>

            {/* Operador */}
            <div className="relative shrink-0" ref={menuRef}>
              <button
                onClick={() => setMenuOpen((o) => !o)}
                className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg hover:bg-camp-600 transition"
              >
                <div className="w-8 h-8 rounded-full bg-ember-400 flex items-center justify-center font-bold text-sm">
                  {operator?.name?.[0]?.toUpperCase() || '?'}
                </div>
                <span className="text-sm font-semibold hidden sm:block max-w-28 truncate">
                  {operator?.name}
                </span>
                <ChevronDown className="w-4 h-4 opacity-70" />
              </button>
              {menuOpen && (
                <div className="animate-pop absolute right-0 mt-2 w-56 bg-white rounded-xl shadow-lg border border-sand-200 py-1 text-camp-800">
                  <div className="px-4 py-2 text-xs text-camp-400 border-b border-sand-100">
                    Operando como
                    <div className="text-sm font-bold text-camp-700 truncate">{operator?.name}</div>
                  </div>
                  <button
                    onClick={() => { setManageOpen(true); setMenuOpen(false) }}
                    className="w-full flex items-center gap-2 px-4 py-2.5 text-sm hover:bg-sand-50"
                  >
                    <UserCog className="w-4 h-4" /> Gerenciar operadores
                  </button>
                  <button
                    onClick={() => { clear(); setMenuOpen(false) }}
                    className="w-full flex items-center gap-2 px-4 py-2.5 text-sm hover:bg-sand-50 text-rose-600"
                  >
                    <LogOut className="w-4 h-4" /> Trocar operador
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">{children}</main>

      <ManageOperators open={manageOpen} onClose={() => setManageOpen(false)} />
    </div>
  )
}

function ManageOperators({ open, onClose }) {
  const toast = useToast()
  const { operator } = useOperator()
  const [list, setList] = useState([])
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)

  async function load() {
    try {
      setList(await api.listOperators())
    } catch (e) {
      toast.error(e.message)
    }
  }
  useEffect(() => {
    if (open) load()
  }, [open])

  async function add(e) {
    e.preventDefault()
    if (!name.trim()) return
    setBusy(true)
    try {
      await api.createOperator(name.trim())
      setName('')
      toast.success('Operador cadastrado!')
      load()
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function remove(op) {
    try {
      await api.deleteOperator(op.id)
      toast.success('Operador removido.')
      load()
    } catch (e) {
      toast.error(e.message)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title="Operadores (administradores)">
      <p className="text-sm text-camp-500 mb-4">
        Todo operador é administrador e pode fazer tudo. Cada lançamento registra quem o fez.
      </p>
      <form onSubmit={add} className="flex gap-2 mb-5">
        <Input placeholder="Nome do novo operador" value={name} onChange={(e) => setName(e.target.value)} />
        <Button type="submit" disabled={busy || !name.trim()}>
          <Plus className="w-4 h-4" /> Add
        </Button>
      </form>
      <div className="space-y-2">
        {list.map((op) => (
          <div key={op.id} className="flex items-center justify-between p-3 rounded-xl bg-white border border-sand-200">
            <span className="font-semibold text-camp-800">
              {op.name}
              {operator?.id === op.id && <span className="text-xs text-ember-500 ml-2">(você)</span>}
            </span>
            {operator?.id !== op.id && (
              <button onClick={() => remove(op)} className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-50">
                <Trash2 className="w-4 h-4" />
              </button>
            )}
          </div>
        ))}
      </div>
    </Modal>
  )
}
