// Conversao centavos <-> reais. A API fala em centavos (inteiro); a tela em R$.

export function brl(cents) {
  const n = (cents ?? 0) / 100
  return n.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

// Converte um valor digitado em reais (number ou string "12,50"/"12.50") para centavos.
export function toCents(value) {
  if (value === '' || value === null || value === undefined) return null
  if (typeof value === 'number') return Math.round(value * 100)
  const norm = String(value).trim().replace(/[R$\s]/g, '').replace(',', '.')
  const f = Number(norm)
  if (Number.isNaN(f)) return null
  return Math.round(f * 100)
}

// Para inputs: centavos -> "12.50" (string editavel)
export function centsToInput(cents) {
  if (cents === null || cents === undefined || cents === '') return ''
  return (cents / 100).toFixed(2)
}
