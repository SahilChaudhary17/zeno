import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from '@/app'
import { captureTouch } from '@/shared/lib/attribution'
import { reportErrors } from '@/shared/lib/telemetry'

// Before the router reads the address.
captureTouch()
reportErrors()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
