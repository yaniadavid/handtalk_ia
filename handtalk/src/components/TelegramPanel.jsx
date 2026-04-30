import { useState } from 'react'
import StatusBadge from './StatusBadge'
import './TelegramPanel.css'

function TelegramPanel({ prediction, enabled }) {
  const [status, setStatus] = useState('pendiente')
  const telegramChatId = (import.meta.env.VITE_TELEGRAM_CHAT_ID ?? '').trim()
  const message = prediction
    ? `Seña detectada: ${prediction.word} (${prediction.confidence}%)`
    : 'Mensaje de prueba desde frontend'

  const handleSendTelegram = async () => {
    if (!enabled) return
    if (!telegramChatId) {
      setStatus('error')
      console.error('Falta VITE_TELEGRAM_CHAT_ID en frontend/.env')
      setTimeout(() => setStatus('pendiente'), 3000)
      return
    }

    const textToSend = prediction
      ? `<b>Seña detectada:</b> ${prediction.word}\n<b>Confianza:</b> ${prediction.confidence}%`
      : '<b>HandTalk:</b> Mensaje de prueba desde frontend'

    setStatus('enviando')

    try {
      const response = await fetch('http://localhost:8000/api/telegram/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: textToSend,
          chat_id: telegramChatId,
        }),
      })

      const result = await response.json()

      if (result.ok) {
        setStatus('enviado')
        setTimeout(() => setStatus('pendiente'), 2000)
      } else {
        setStatus('error')
        console.error('Error Telegram:', result.result)
        setTimeout(() => setStatus('pendiente'), 3000)
      }
    } catch (error) {
      console.error('Error:', error)
      setStatus('error')
      setTimeout(() => setStatus('pendiente'), 3000)
    }
  }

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
          onClick={handleSendTelegram}
          disabled={!enabled || status === 'enviando' || !telegramChatId}
        >
          {status === 'enviando' ? ' Enviando...' : ' Enviar a Telegram'}
        </button>
        {!enabled && <span className="telegram-disabled">Telegram desactivado</span>}
        {!telegramChatId && (
          <span className="telegram-disabled">Configura VITE_TELEGRAM_CHAT_ID para enviar mensajes</span>
        )}
        {status === 'error' && <span className="telegram-error">Error al enviar</span>}
      </div>
    </div>
  )
}

export default TelegramPanel
