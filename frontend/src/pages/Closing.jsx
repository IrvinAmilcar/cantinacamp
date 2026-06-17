import { useEffect, useState } from 'react'
import {
  FlagTriangleRight, HandCoins, Gift, HelpCircle, Printer, FileDown,
} from 'lucide-react'
import jsPDF from 'jspdf'
import autoTable from 'jspdf-autotable'
import { api } from '../api'
import { brl } from '../money'
import { useToast } from '../state'
import { Button, Card, EmptyState, Spinner } from '../components/ui'

const DISP = {
  refund: { label: 'Devolver', color: 'camp', icon: HandCoins },
  offering: { label: 'Oferta', color: 'ember', icon: Gift },
  null: { label: 'Indefinido', color: 'slate', icon: HelpCircle },
}

function exportPDF(data) {
  const doc = new jsPDF()
  const green = [37, 106, 71]
  const orange = [189, 90, 9]
  doc.setFontSize(18)
  doc.text('CantinaCamp - Encerramento', 14, 18)
  doc.setFontSize(10)
  doc.setTextColor(120)
  doc.text(`Gerado em ${new Date().toLocaleString('pt-BR')}`, 14, 25)
  doc.setTextColor(0)

  autoTable(doc, {
    startY: 32,
    head: [['Resumo', 'Valor']],
    body: [
      ['A devolver aos pais', brl(data.total_to_refund_cents)],
      ['Vira oferta', brl(data.total_offering_cents)],
      ['Ainda indefinido', brl(data.total_undecided_cents)],
      ['Equipe deve pagar', brl(data.total_staff_debt_cents)],
    ],
    theme: 'grid',
    headStyles: { fillColor: green },
  })

  if (data.campers.length) {
    doc.text('Acampantes com saldo restante', 14, doc.lastAutoTable.finalY + 10)
    autoTable(doc, {
      startY: doc.lastAutoTable.finalY + 13,
      head: [['Nome', 'Quarto', 'Saldo', 'Destino']],
      body: data.campers.map((c) => [
        c.name, c.room || '-', brl(c.balance_cents), DISP[String(c.final_disposition)].label,
      ]),
      headStyles: { fillColor: green },
    })
  }

  if (data.staff.length) {
    doc.text('Equipe - contas a acertar', 14, doc.lastAutoTable.finalY + 10)
    autoTable(doc, {
      startY: doc.lastAutoTable.finalY + 13,
      head: [['Nome', 'Valor a pagar']],
      body: data.staff.map((s) => [s.name, brl(s.debt_cents)]),
      headStyles: { fillColor: orange },
    })
  }

  doc.save('encerramento_cantinacamp.pdf')
}

export default function Closing() {
  const toast = useToast()
  const [data, setData] = useState(null)

  async function load() {
    try {
      setData(await api.closing())
    } catch (e) {
      toast.error(e.message)
    }
  }
  useEffect(() => { load() }, [])

  async function setDisp(id, value) {
    try {
      await api.setDisposition(id, value)
      load()
    } catch (e) {
      toast.error(e.message)
    }
  }

  if (!data) {
    return <div className="flex justify-center py-20"><Spinner className="w-8 h-8 text-camp-400" /></div>
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h1 className="text-2xl font-black text-camp-800 flex items-center gap-2">
          <FlagTriangleRight className="w-6 h-6 text-ember-400" /> Encerramento do acampamento
        </h1>
        <div className="flex gap-2 print:hidden">
          <Button variant="outline" onClick={() => window.print()}>
            <Printer className="w-4 h-4" /> Imprimir
          </Button>
          <Button onClick={() => exportPDF(data)}>
            <FileDown className="w-4 h-4" /> Exportar PDF
          </Button>
        </div>
      </div>

      {/* Resumo */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Summary icon={HandCoins} color="camp" label="A devolver aos pais" value={brl(data.total_to_refund_cents)} />
        <Summary icon={Gift} color="ember" label="Vira oferta" value={brl(data.total_offering_cents)} />
        <Summary icon={HelpCircle} color="slate" label="Ainda indefinido" value={brl(data.total_undecided_cents)} />
        <Summary icon={HandCoins} color="rose" label="Equipe deve pagar" value={brl(data.total_staff_debt_cents)} />
      </div>

      {/* Acampantes com saldo */}
      <Card className="p-5">
        <h3 className="font-bold text-camp-800 mb-1">Acampantes com saldo restante</h3>
        <p className="text-sm text-camp-500 mb-4">Marque o destino do saldo de cada um: devolver aos pais ou ficar de oferta.</p>
        {data.campers.length === 0 ? (
          <EmptyState icon={HandCoins} title="Nenhum acampante com saldo" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="text-left text-xs font-bold text-camp-400 uppercase border-b border-sand-200">
                  <th className="py-2 px-2">Nome</th>
                  <th className="py-2 px-2 hidden sm:table-cell">Quarto</th>
                  <th className="py-2 px-2 text-right">Saldo</th>
                  <th className="py-2 px-2 text-right">Destino</th>
                </tr>
              </thead>
              <tbody>
                {data.campers.map((c) => (
                  <tr key={c.id} className="border-b border-sand-100 last:border-0">
                    <td className="py-3 px-2 font-semibold text-camp-800">{c.name}</td>
                    <td className="py-3 px-2 hidden sm:table-cell text-sm text-camp-500">{c.room || '—'}</td>
                    <td className="py-3 px-2 text-right font-bold text-camp-700">{brl(c.balance_cents)}</td>
                    <td className="py-3 px-2">
                      <div className="flex gap-1 justify-end print:hidden">
                        {[null, 'refund', 'offering'].map((opt) => {
                          const meta = DISP[String(opt)]
                          const active = c.final_disposition === opt || (opt === null && !c.final_disposition)
                          return (
                            <button
                              key={String(opt)}
                              onClick={() => setDisp(c.id, opt)}
                              className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition ${
                                active ? 'bg-camp-600 text-white' : 'bg-sand-100 text-camp-500 hover:bg-sand-200'
                              }`}
                            >
                              {meta.label}
                            </button>
                          )
                        })}
                      </div>
                      <div className="hidden print:block text-right text-sm">
                        {DISP[String(c.final_disposition)].label}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Equipe devedora */}
      <Card className="p-5">
        <h3 className="font-bold text-camp-800 mb-1">Equipe — contas a acertar</h3>
        <p className="text-sm text-camp-500 mb-4">Cada membro paga à igreja o valor consumido.</p>
        {data.staff.length === 0 ? (
          <EmptyState icon={HandCoins} title="Nenhuma dívida pendente" subtitle="Toda a equipe está quitada." />
        ) : (
          <div className="space-y-2">
            {data.staff.map((s) => (
              <div key={s.id} className="flex items-center justify-between p-3 rounded-xl bg-sand-50 border border-sand-200">
                <span className="font-semibold text-camp-800">{s.name}</span>
                <span className="font-bold text-rose-500">{brl(s.debt_cents)}</span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}

function Summary({ icon: Icon, color, label, value }) {
  const colors = {
    camp: 'bg-camp-100 text-camp-600',
    ember: 'bg-ember-100 text-ember-600',
    rose: 'bg-rose-100 text-rose-500',
    slate: 'bg-sand-200 text-camp-600',
  }
  return (
    <Card className="p-5">
      <div className={`inline-flex p-2.5 rounded-xl mb-2 ${colors[color]}`}>
        <Icon className="w-6 h-6" />
      </div>
      <p className="text-xs font-semibold text-camp-400 uppercase">{label}</p>
      <p className="text-xl font-black text-camp-800">{value}</p>
    </Card>
  )
}
