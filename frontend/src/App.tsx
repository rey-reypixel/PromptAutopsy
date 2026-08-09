import { NavLink, Outlet } from 'react-router-dom'

export default function App() {
  return (
    <div className="layout">
      <nav className="nav">
        <h1>🔪🩸 PromptAutopsy</h1>
        <NavLink to="/" end>
          Dashboard
        </NavLink>
        <NavLink to="/new">New Run</NavLink>
      </nav>
      <Outlet />
    </div>
  )
}
