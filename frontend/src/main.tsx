import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import './styles.css'
import App from './App.tsx'
import Dashboard from './pages/Dashboard.tsx'
import NewRun from './pages/NewRun.tsx'
import RunDetail from './pages/RunDetail.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />}>
          <Route index element={<Dashboard />} />
          <Route path="new" element={<NewRun />} />
          <Route path="runs/:runId" element={<RunDetail />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
