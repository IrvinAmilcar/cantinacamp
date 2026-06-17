import { useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import { api } from '../api'
import { brl } from '../money'
import { useDebounce } from '../hooks'
import { Input, Badge } from './ui'

// Busca de pessoas reutilizavel. Chama onPick(person) ao escolher.
export default function PeoplePicker({ onPick, exclude = [], autoFocus = false }) {
  const [term, setTerm] = useState('')
  const debounced = useDebounce(term, 250)
  const [results, setResults] = useState([])

  useEffect(() => {
    let alive = true
    api
      .listPeople({ search: debounced })
      .then((r) => alive && setResults(r))
      .catch(() => {})
    return () => {
      alive = false
    }
  }, [debounced])

  const visible = results.filter((p) => !exclude.includes(p.id))

  return (
    <div>
      <div className="relative mb-3">
        <Search className="w-5 h-5 text-camp-300 absolute left-3 top-3" />
        <Input
          autoFocus={autoFocus}
          className="pl-10"
          placeholder="Buscar por nome ou quarto..."
          value={term}
          onChange={(e) => setTerm(e.target.value)}
        />
      </div>
      <div className="space-y-1.5 max-h-72 overflow-y-auto">
        {visible.map((p) => (
          <button
            key={p.id}
            onClick={() => onPick(p)}
            className="w-full flex items-center justify-between p-3 rounded-xl border border-sand-200 hover:border-camp-400 hover:bg-camp-50 transition text-left"
          >
            <div>
              <div className="font-semibold text-camp-800">{p.name}</div>
              <div className="text-xs text-camp-400">
                {p.type === 'camper' ? p.room || 'Acampante' : 'Equipe'}
              </div>
            </div>
            <BalancePill person={p} />
          </button>
        ))}
        {visible.length === 0 && (
          <p className="text-sm text-camp-400 text-center py-6">Ninguém encontrado.</p>
        )}
      </div>
    </div>
  )
}

export function BalancePill({ person }) {
  const negative = person.balance_cents < 0
  const zero = person.balance_cents === 0
  return (
    <Badge color={negative ? 'rose' : zero ? 'slate' : 'camp'}>{brl(person.balance_cents)}</Badge>
  )
}
