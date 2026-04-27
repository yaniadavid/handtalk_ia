import './Header.css'

function Header() {
  return (
    <header className="header">
      <div className="header-content">
        <div className="header-logo">
          <span className="header-icon">🤟</span>
          <div className="header-text">
            <h1 className="header-title">HandTalk AI</h1>
            <p className="header-subtitle">Reconocimiento de señas</p>
          </div>
        </div>
      </div>
    </header>
  )
}

export default Header
