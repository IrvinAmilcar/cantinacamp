import { useState } from 'react'
import { useOperator } from './state'
import Onboarding from './components/Onboarding'
import Layout from './components/Layout'
import Caixa from './pages/Caixa'
import People from './pages/People'
import Snacks from './pages/Snacks'
import Dashboard from './pages/Dashboard'
import Closing from './pages/Closing'

export default function App() {
  const { operator } = useOperator()
  const [tab, setTab] = useState('caixa')

  // Sem operador selecionado -> tela de abertura.
  if (!operator) return <Onboarding />

  return (
    <Layout active={tab} onNavigate={setTab}>
      {tab === 'caixa' && <Caixa />}
      {tab === 'acampantes' && <People type="camper" key="camper" />}
      {tab === 'equipe' && <People type="staff" key="staff" />}
      {tab === 'lanches' && <Snacks />}
      {tab === 'dashboard' && <Dashboard />}
      {tab === 'encerramento' && <Closing />}
    </Layout>
  )
}
