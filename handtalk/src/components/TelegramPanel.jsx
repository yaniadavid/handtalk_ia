import StatusBadge from './StatusBadge'
import './TelegramPanel.css'

function TelegramPanel({ prediction, status, onSend, enabled }) {
  const message = prediction ? `Seña detectada: ${prediction.word}` : ''

  return (
    <div className="card telegram-card">
      <div className="card-title">
        Telegram
        <StatusBadge status={status} />
      </div>
      <div className="telegram-content">
        <div className="telegram-message">
          <span className="telegram-label">Mensaje</span>
          <div className="telegram-preview">
            {message || 'Sin mensaje'}
          </div>
        </div>
        <button 
          className="btn btn-primary telegram-btn"
          onClick={onSend}
          disabled={!prediction || !enabled || status === 'enviando'}
        >
          {status === 'enviando' ? ' Enviando...' : ' Enviar a Telegram'}
        </button>
        {!enabled && (
          <span className="telegram-disabled">Telegram desactivado</span>
        )}
      </div>
    </div>
  )
}

export default TelegramPanel
