import { useMemo, useState } from 'react'
import { Upload, Download, FileSpreadsheet, Loader2, CheckCircle2, AlertTriangle } from 'lucide-react'
import { api } from '../api'
import { brl, toCents } from '../money'
import { useOperator, useToast } from '../state'
import { Button, Modal, Field } from './ui'

const TEMPLATE =
  '﻿nome;quarto;responsavel;saldo\n' +
  'João Silva;Quarto 1 - Leões;Carlos e Ana Silva;50,00\n' +
  'Maria Souza;Quarto 2 - Águias;Ana Souza;30\n' +
  'Pedro Santos;Quarto 1 - Leões;Roberto Santos;\n'

function parseRows(text) {
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean)
  if (!lines.length) return []
  const hasHeader = lines[0].toLowerCase().replace('﻿', '').startsWith('nome')
  const dataLines = hasHeader ? lines.slice(1) : lines
  return dataLines.map((line, i) => {
    const sep = line.includes(';') ? ';' : ','
    const cols = line.split(sep).map((c) => c.trim().replace(/^"|"$/g, ''))
    const [nome = '', quarto = '', responsavel = '', saldo = ''] = cols
    const errors = []
    if (!nome) errors.push('sem nome')
    if (!responsavel) errors.push('sem responsável')
    let saldoCents = 0
    if (saldo) {
      const c = toCents(saldo)
      if (c === null || c < 0) errors.push('saldo inválido')
      else saldoCents = c
    }
    return { i, nome, quarto, responsavel, saldo, saldoCents, errors }
  })
}

function downloadTemplate() {
  const blob = new Blob([TEMPLATE], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'modelo_acampantes.csv'
  a.click()
  URL.revokeObjectURL(url)
}

export default function ImportCampers({ open, onClose, onDone }) {
  const { operator } = useOperator()
  const toast = useToast()
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)

  const rows = useMemo(() => parseRows(text), [text])
  const valid = rows.filter((r) => r.errors.length === 0)
  const invalid = rows.length - valid.length

  async function onFile(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setText(await file.text())
  }

  async function doImport() {
    if (!valid.length) return
    setBusy(true)
    let ok = 0
    const fails = []
    for (const r of valid) {
      try {
        const data = { type: 'camper', name: r.nome, room: r.quarto || undefined, responsible: r.responsavel }
        if (r.saldoCents > 0) {
          data.initial_balance_cents = r.saldoCents
          data.operator_id = operator.id
        }
        await api.createPerson(data)
        ok++
      } catch (e) {
        fails.push(`${r.nome}: ${e.message}`)
      }
    }
    setBusy(false)
    if (ok) toast.success(`${ok} acampante(s) importado(s)!`)
    if (fails.length) toast.error(`${fails.length} falharam. Ex: ${fails[0]}`)
    setText('')
    onDone?.()
    onClose()
  }

  return (
    <Modal open={open} onClose={onClose} title="Importar acampantes" maxWidth="max-w-2xl">
      <div className="space-y-4">
        <div className="bg-sand-100 rounded-xl p-4 text-sm text-camp-700">
          <p className="font-semibold mb-1">Formato esperado (separado por ponto-e-vírgula):</p>
          <code className="block bg-white rounded-lg px-3 py-2 text-xs text-camp-600 border border-sand-200">
            nome;quarto;responsavel;saldo
          </code>
          <p className="mt-2 text-camp-500">
            O <b>saldo</b> (em reais, ex: 50,00) é opcional. <b>Nome</b> e <b>responsável</b> são obrigatórios.
          </p>
          <button onClick={downloadTemplate} className="mt-2 inline-flex items-center gap-1.5 text-camp-700 font-semibold hover:text-camp-900">
            <Download className="w-4 h-4" /> Baixar modelo (.csv)
          </button>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <label className="flex-1 cursor-pointer">
            <div className="flex items-center justify-center gap-2 px-4 py-3 rounded-xl border-2 border-dashed border-sand-300 hover:border-camp-400 hover:bg-camp-50 transition text-camp-600 font-semibold">
              <Upload className="w-5 h-5" /> Escolher arquivo .csv / .txt
            </div>
            <input type="file" accept=".csv,.txt,text/csv,text/plain" className="hidden" onChange={onFile} />
          </label>
        </div>

        <Field label="...ou cole os dados aqui">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={5}
            placeholder={'João Silva;Quarto 1;Carlos Silva;50,00\nMaria Souza;Quarto 2;Ana Souza;30'}
            className="w-full px-3.5 py-2.5 rounded-xl border border-sand-300 bg-white text-sm font-mono focus:outline-none focus:ring-2 focus:ring-camp-400"
          />
        </Field>

        {/* Pré-visualização */}
        {rows.length > 0 && (
          <div>
            <div className="flex items-center gap-3 mb-2 text-sm">
              <span className="flex items-center gap-1 text-camp-600 font-semibold">
                <CheckCircle2 className="w-4 h-4" /> {valid.length} válido(s)
              </span>
              {invalid > 0 && (
                <span className="flex items-center gap-1 text-rose-500 font-semibold">
                  <AlertTriangle className="w-4 h-4" /> {invalid} com problema
                </span>
              )}
            </div>
            <div className="max-h-56 overflow-y-auto rounded-xl border border-sand-200">
              <table className="w-full text-sm">
                <thead className="bg-sand-100 text-camp-500 text-xs uppercase sticky top-0">
                  <tr>
                    <th className="text-left py-2 px-3">Nome</th>
                    <th className="text-left py-2 px-3 hidden sm:table-cell">Quarto</th>
                    <th className="text-left py-2 px-3">Responsável</th>
                    <th className="text-right py-2 px-3">Saldo</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.i} className={`border-t border-sand-100 ${r.errors.length ? 'bg-rose-50' : ''}`}>
                      <td className="py-2 px-3 font-medium text-camp-800">
                        {r.nome || <span className="text-rose-400 italic">—</span>}
                        {r.errors.length > 0 && (
                          <div className="text-xs text-rose-500">{r.errors.join(', ')}</div>
                        )}
                      </td>
                      <td className="py-2 px-3 hidden sm:table-cell text-camp-500">{r.quarto || '—'}</td>
                      <td className="py-2 px-3 text-camp-500">{r.responsavel || '—'}</td>
                      <td className="py-2 px-3 text-right text-camp-600">{r.saldoCents > 0 ? brl(r.saldoCents) : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        <Button className="w-full" disabled={!valid.length || busy} onClick={doImport}>
          {busy ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            <>
              <FileSpreadsheet className="w-5 h-5" /> Importar {valid.length || ''} acampante(s)
            </>
          )}
        </Button>
      </div>
    </Modal>
  )
}
