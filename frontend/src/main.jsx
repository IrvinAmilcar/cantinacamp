import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App'
import { OperatorProvider, ToastProvider } from './state'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ToastProvider>
      <OperatorProvider>
        <App />
      </OperatorProvider>
    </ToastProvider>
  </StrictMode>,
)
