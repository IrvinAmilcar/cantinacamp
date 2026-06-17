import { useEffect, useState } from 'react'
import {
  TrendingUp, ShoppingCart, Wallet, HandCoins, PieChart, History, Loader2,
} from 'lucide-react'
import { api } from '../api'
import { brl } from '../money'
import { useToast } from '../state'
import { Card, EmptyState, Spinner } from '../components/ui'

export default function Dashboard() {
  const toast = useToast()
  const [data, setData] = useState(null)
  const [sales, setSales] = useState([])

  useEffect(() => {
    Promise.all([api.dashboard(), api.listSales(8)])
      .then(([d, s]) => { setData(d); setSales(s) })
      .catch((e) => toast.error(e.message))
  }, [])

  if (!data) {
    return <div className="flex justify-center py-20"><Spinner className="w-8 h-8 text-camp-400" /></div>
  }

  const maxQty = Math.max(1, ...data.top_snacks.map((s) => s.qty))

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-black text-camp-800 flex items-center gap-2">
        <PieChart className="w-6 h-6 text-ember-400" /> Painel
      </h1>

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Stat icon={TrendingUp} color="camp" label="Créditos recebidos" value={brl(data.total_deposits_cents)} sub={`${data.camper_count} acampantes`} />
        <Stat icon={ShoppingCart} color="ember" label="Total consumido" value={brl(data.total_purchases_cents)} sub={`${data.sales_count} vendas`} />
        <Stat icon={Wallet} color="camp" label="Saldo retido (cartões)" value={brl(data.campers_retained_cents)} sub="ainda não gasto" />
        <Stat icon={HandCoins} color="rose" label="Dívida da equipe" value={brl(data.staff_debt_cents)} sub={`${data.staff_count} membros`} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Mais vendidos */}
        <Card className="p-5">
          <h3 className="font-bold text-camp-800 mb-4 flex items-center gap-2">
            <PieChart className="w-5 h-5 text-camp-500" /> Lanches mais vendidos
          </h3>
          {data.top_snacks.length === 0 ? (
            <EmptyState icon={ShoppingCart} title="Sem vendas ainda" />
          ) : (
            <div className="space-y-3">
              {data.top_snacks.map((s, i) => (
                <div key={i} className="flex items-center gap-3">
                  <div className="w-28 text-sm font-medium text-camp-700 truncate">{s.name}</div>
                  <div className="flex-1 h-3.5 bg-sand-100 rounded-full overflow-hidden">
                    <div className="h-full bg-ember-400 rounded-full transition-all" style={{ width: `${(s.qty / maxQty) * 100}%` }} />
                  </div>
                  <div className="w-8 text-right text-sm font-bold text-camp-600">{s.qty}</div>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Últimas vendas */}
        <Card className="p-5">
          <h3 className="font-bold text-camp-800 mb-4 flex items-center gap-2">
            <History className="w-5 h-5 text-camp-500" /> Últimas vendas
          </h3>
          {sales.length === 0 ? (
            <EmptyState icon={History} title="Nenhuma venda registrada" />
          ) : (
            <div className="space-y-2">
              {sales.map((sale) => {
                const isReversal = !!sale.reversal_of_sale_id
                const isReversed = !!sale.reversed_by_sale_id
                return (
                  <div key={sale.id} className="flex items-center justify-between p-3 rounded-xl bg-sand-50 border border-sand-200">
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-camp-800 truncate">
                        {sale.items.length > 0
                          ? sale.items.map((i) => `${i.qty}× ${i.name_snapshot}`).join(', ')
                          : isReversal ? 'Estorno' : '—'}
                        {sale.participant_count > 1 && (
                          <span className="ml-1 text-xs text-camp-400">({sale.participant_count} pessoas)</span>
                        )}
                      </div>
                      <div className="text-xs text-camp-400">{new Date(sale.created_at).toLocaleString('pt-BR')}</div>
                    </div>
                    <span className={`font-bold whitespace-nowrap ${isReversed ? 'text-camp-300 line-through' : isReversal ? 'text-ember-500' : 'text-rose-500'}`}>
                      {isReversal ? '+' : '−'} {brl(sale.total_cents)}
                    </span>
                  </div>
                )
              })}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}

function Stat({ icon: Icon, color, label, value, sub }) {
  const colors = {
    camp: 'bg-camp-100 text-camp-600',
    ember: 'bg-ember-100 text-ember-600',
    rose: 'bg-rose-100 text-rose-500',
  }
  return (
    <Card className="p-5 flex items-center gap-4">
      <div className={`p-3 rounded-2xl ${colors[color]}`}>
        <Icon className="w-7 h-7" />
      </div>
      <div className="min-w-0">
        <p className="text-xs font-semibold text-camp-400 uppercase">{label}</p>
        <p className="text-xl font-black text-camp-800 truncate">{value}</p>
        <p className="text-xs text-camp-400">{sub}</p>
      </div>
    </Card>
  )
}
