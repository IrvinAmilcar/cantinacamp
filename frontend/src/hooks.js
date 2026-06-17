import { useEffect, useState } from 'react'

export function useDebounce(value, delay = 250) {
  const [v, setV] = useState(value)
  useEffect(() => {
    const t = setTimeout(() => setV(value), delay)
    return () => clearTimeout(t)
  }, [value, delay])
  return v
}

// Reparte um total (em centavos) igualmente entre n pessoas, distribuindo a
// sobra de centavos nas primeiras. Soma sempre fecha exatamente com o total.
export function splitEqually(total, n) {
  if (n <= 0) return []
  const base = Math.floor(total / n)
  const rest = total - base * n
  return Array.from({ length: n }, (_, i) => base + (i < rest ? 1 : 0))
}
