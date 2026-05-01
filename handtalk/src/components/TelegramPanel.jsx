import { useState, useEffect, useRef } from 'react'
import StatusBadge from './StatusBadge'
import './TelegramPanel.css'

function TelegramPanel({ prediction, enabled, onMessageSent,  messageFormat }) {
  const [status, setStatus] = useState('pendiente')
  const [mensaje, setMensaje] = useState('')  // ← caja de texto editable
  const telegramChatId = (import.meta.env.VITE_TELEGRAM_CHAT_ID ?? '').trim()

  // Escuchar ESPACIO y BACKSPACE globalmente
  useEffect(() => {
    const handleKeyDown = (e) => {
      // ESPACIO = agregar seña actual al mensaje
     if (e.code === 'Space' && prediction?.word) {
      e.preventDefault()
      const palabraFormateada = messageFormat
        ? messageFormat.replace("{palabra}", prediction.word)
        : prediction.word
      setMensaje(prev => prev ? prev + ' ' + palabraFormateada : palabraFormateada)
    }
      // BACKSPACE = borrar última palabra
      if (e.code === 'Backspace') {
        setMensaje(prev => {
          const palabras = prev.trim().split(' ')
          palabras.pop()
          return palabras.join(' ')
        })
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [prediction,messageFormat])

  const handleSendTelegram = async () => {
    if (!enabled || !mensaje.trim()) return
    if (!telegramChatId) {
      setStatus('error')
      setTimeout(() => setStatus('pendiente'), 3000)
      return
    }

    setStatus('enviando')

    try {
      const response = await fetch('http://localhost:8000/api/telegram/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: mensaje, chat_id: telegramChatId }),
      })

      const result = await response.json()

      if (result.ok) {
        setStatus('enviado')
        if (onMessageSent && prediction) {
          onMessageSent(prediction.word, prediction.confidence)
        }
        setMensaje('') // limpiar después de enviar
        setTimeout(() => setStatus('pendiente'), 2000)
      } else {
        setStatus('error')
        setTimeout(() => setStatus('pendiente'), 3000)
      }
    } catch (error) {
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
          <span className="telegram-label">
            Mensaje — ESPACIO para agregar seña, BACKSPACE para borrar
          </span>
          {/* Caja editable */}
        <textarea
          className="telegram-preview"
          value={mensaje}
          readOnly
          placeholder="Haz una seña y presiona ESPACIO..."
          rows={3}
          style={{ width: '100%', resize: 'none', fontFamily: 'inherit' }}
        />
        </div>
        <button
          className="btn btn-primary telegram-btn"
          onClick={handleSendTelegram}
          disabled={!enabled || status === 'enviando' || !telegramChatId || !mensaje.trim()}
        >
          {status === 'enviando' ? '⏳ Enviando...' : '✈ Enviar a Telegram'}
        </button>
        {!enabled && <span className="telegram-disabled">Telegram desactivado</span>}
        {!telegramChatId && <span className="telegram-disabled">Configura VITE_TELEGRAM_CHAT_ID</span>}
        {status === 'error' && <span className="telegram-error">Error al enviar</span>}
      </div>
    </div>
  )
}

export default TelegramPanel