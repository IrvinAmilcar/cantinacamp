// Cliente da API CantinaCamp.
// Base: mesmo host onde a pagina foi aberta, porta 8000. Assim funciona tanto
// no PC do servidor (localhost) quanto em outro quiosque (IP do servidor).
const BASE =
  import.meta.env.VITE_API_URL || `http://${location.hostname}:8000`

async function req(method, path, body) {
  let res
  try {
    res = await fetch(BASE + path, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new Error('Sem conexão com o servidor. Ele está ligado?')
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    const msg =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg).join(' • ')
          : 'Algo deu errado.'
    throw new Error(msg)
  }
  return data
}

export const api = {
  base: BASE,
  // setup / operadores
  getSetup: () => req('GET', '/setup'),
  listOperators: () => req('GET', '/operators'),
  createOperator: (name) => req('POST', '/operators', { name }),
  deleteOperator: (id) => req('DELETE', `/operators/${id}`),

  // pessoas
  listPeople: ({ type, search, active = true } = {}) => {
    const p = new URLSearchParams()
    if (type) p.set('type', type)
    if (search) p.set('search', search)
    p.set('active', active)
    return req('GET', `/people?${p.toString()}`)
  },
  getPerson: (id) => req('GET', `/people/${id}`),
  createPerson: (data) => req('POST', '/people', data),
  updatePerson: (id, data) => req('PATCH', `/people/${id}`, data),
  setDisposition: (id, final_disposition) =>
    req('PATCH', `/people/${id}/disposition`, { final_disposition }),
  addCredit: (id, data) => req('POST', `/people/${id}/credit`, data),
  getStatement: (id) => req('GET', `/people/${id}/statement`),

  // lanches
  listSnacks: () => req('GET', '/snacks'),
  createSnack: (data) => req('POST', '/snacks', data),
  updateSnack: (id, data) => req('PATCH', `/snacks/${id}`, data),
  deleteSnack: (id) => req('DELETE', `/snacks/${id}`),

  // vendas
  createSale: (data) => req('POST', '/sales', data),
  listSales: (limit = 30) => req('GET', `/sales?limit=${limit}`),
  reverseSale: (id, data) => req('POST', `/sales/${id}/reverse`, data),

  // relatorios
  dashboard: () => req('GET', '/reports/dashboard'),
  closing: () => req('GET', '/reports/closing'),
}
