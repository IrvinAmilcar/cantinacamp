import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { CheckCircle2, AlertTriangle, X } from 'lucide-react'

// ============ Operador atual (quem esta operando) ============
// A cada carregamento do app NINGUEM esta logado: a tela de abertura sempre
// pergunta "quem esta operando". Guardamos so o ULTIMO operador (para destacar
// na lista, 1 clique). Durante a sessao (sem recarregar) o operador permanece.
const OperatorCtx = createContext(null)
const LAST_KEY = 'cantinacamp.lastOperator'

export function OperatorProvider({ children }) {
  const [operator, setOperator] = useState(null)
  const [lastOperator, setLastOperator] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(LAST_KEY)) || null
    } catch {
      return null
    }
  })

  const select = useCallback((op) => {
    setOperator(op)
    setLastOperator(op)
    localStorage.setItem(LAST_KEY, JSON.stringify(op))
  }, [])

  // "Trocar operador": volta para a tela de selecao (mantem o ultimo para destaque).
  const clear = useCallback(() => setOperator(null), [])

  return (
    <OperatorCtx.Provider value={{ operator, lastOperator, select, clear }}>
      {children}
    </OperatorCtx.Provider>
  )
}

export const useOperator = () => useContext(OperatorCtx)

// ============ Toasts (notificacoes no lugar do alert) ============
const ToastCtx = createContext(null)

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const idRef = useRef(0)

  const remove = useCallback((id) => {
    setToasts((t) => t.filter((x) => x.id !== id))
  }, [])

  const push = useCallback(
    (message, type = 'success') => {
      const id = ++idRef.current
      setToasts((t) => [...t, { id, message, type }])
      setTimeout(() => remove(id), 4000)
    },
    [remove],
  )

  const toast = {
    success: (m) => push(m, 'success'),
    error: (m) => push(m, 'error'),
  }

  return (
    <ToastCtx.Provider value={toast}>
      {children}
      <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`animate-toast flex items-center gap-3 rounded-xl px-4 py-3 shadow-lg text-white max-w-sm ${
              t.type === 'success' ? 'bg-camp-600' : 'bg-rose-600'
            }`}
          >
            {t.type === 'success' ? (
              <CheckCircle2 className="w-5 h-5 shrink-0" />
            ) : (
              <AlertTriangle className="w-5 h-5 shrink-0" />
            )}
            <span className="text-sm font-medium flex-1">{t.message}</span>
            <button onClick={() => remove(t.id)} className="opacity-70 hover:opacity-100">
              <X className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  )
}

export const useToast = () => useContext(ToastCtx)
