import StatusBadge from './StatusBadge'
import './PredictionCard.css'

function PredictionCard({ prediction }) {
  return (
    <div className="card prediction-card">
      <div className="card-title">
        Predicción
      </div>
      {prediction ? (
        <div className="prediction-content">
          <div className="prediction-word">{prediction.word}</div>
          <div className="prediction-confidence">
            <span className="confidence-label">Confianza</span>
            <div className="confidence-bar-container">
              <div 
                className="confidence-bar" 
                style={{ width: `${prediction.confidence}%` }}
              ></div>
            </div>
            <span className="confidence-value">{prediction.confidence}%</span>
          </div>
          <div className="prediction-status">
            <StatusBadge status="activo" />
          </div>
        </div>
      ) : (
        <div className="prediction-empty">
          <span className="empty-icon">👋</span>
          <span>Esperando señas...</span>
        </div>
      )}
    </div>
  )
}

export default PredictionCard
