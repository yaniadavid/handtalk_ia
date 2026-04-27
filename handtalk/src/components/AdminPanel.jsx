import { useState } from 'react'
import './AdminPanel.css'

function AdminPanel({ config, onSave }) {
  const [localConfig, setLocalConfig] = useState(config)

  const handleChange = (key, value) => {
    setLocalConfig(prev => ({ ...prev, [key]: value }))
  }

  const handleSave = () => {
    onSave(localConfig)
  }

  return (
    <div className="card admin-card">
      <div className="card-title">
        Configuración
      </div>
      <div className="admin-content">
        <div className="admin-field">
          <label className="label">Umbral de confianza</label>
          <div className="threshold-input">
            <input
              type="range"
              min="0"
              max="100"
              value={localConfig.threshold}
              onChange={(e) => handleChange('threshold', Number(e.target.value))}
              className="range-input"
            />
            <span className="threshold-value">{localConfig.threshold}%</span>
          </div>
        </div>
        <div className="admin-field">
          <label className="label">Telegram</label>
          <button
            className={`toggle-btn ${localConfig.telegramEnabled ? 'active' : ''}`}
            onClick={() => handleChange('telegramEnabled', !localConfig.telegramEnabled)}
          >
            <span className="toggle-slider"></span>
            <span className="toggle-label">
              {localConfig.telegramEnabled ? 'Activado' : 'Desactivado'}
            </span>
          </button>
        </div>
        <div className="admin-field">
          <label className="label">Formato del mensaje</label>
          <input
            type="text"
            className="input"
            value={localConfig.messageFormat}
            onChange={(e) => handleChange('messageFormat', e.target.value)}
            placeholder="Seña detectada: {palabra}"
          />
        </div>
        <button className="btn btn-success admin-save" onClick={handleSave}>
          Guardar configuración
        </button>
      </div>
    </div>
  )
}

export default AdminPanel
