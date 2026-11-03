import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from '@/app/App'
import './index.css'

async function enableMocking(): Promise<void> {
  if (import.meta.env.VITE_USE_MOCK !== 'true') return
  const { worker } = await import('@/mocks/browser')
  await worker.start({ onUnhandledRequest: 'bypass' })
}

void enableMocking().then(() => {
  const root = document.getElementById('root')
  if (!root) throw new Error('#root element not found')
  createRoot(root).render(
    <StrictMode>
      <App />
    </StrictMode>,
  )
})
