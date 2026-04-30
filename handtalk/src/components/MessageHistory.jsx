import StatusBadge from './StatusBadge'
import './MessageHistory.css'

function MessageHistory({ messages }) {
  return (
    <div className="card history-card">
      <div className="card-title">
        Historial de mensajes
      </div>
      <div className="history-list">
        {messages.length === 0 ? (
          <div className="history-empty">Sin mensajes</div>
        ) : (
          messages.slice().reverse().map(msg => (
            <div key={msg.id} className="history-item">
              <div className="history-main">
                <span className="history-word">{msg.word}</span>
                <span className="history-confidence">{msg.confidence}%</span>
              </div>
              <div className="history-meta">
                <StatusBadge status={msg.status} />
                <span className="history-time">{msg.time}</span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

export default MessageHistory
