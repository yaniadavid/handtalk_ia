import { useState } from 'react'
import Header from './components/Header'
import CameraPreview from './components/CameraPreview'
import PredictionCard from './components/PredictionCard'
import TelegramPanel from './components/TelegramPanel'
import AdminPanel from './components/AdminPanel'
import SignsList from './components/SignsList'
import MessageHistory from './components/MessageHistory'

function App() {
  const [cameraActive] = useState(true)
  const [prediction, setPrediction] = useState(null)
  const [telegramStatus, setTelegramStatus] = useState('pendiente')
  const [messageHistory, setMessageHistory] = useState([
    { id: 1, word: 'Hola', confidence: 95, status: 'enviado', time: '10:30' },
    { id: 2, word: 'Gracias', confidence: 88, status: 'enviado', time: '10:32' },
  ])
  const [config, setConfig] = useState({
    threshold: 70,
    telegramEnabled: true,
    messageFormat: 'Seña detectada: {palabra}',
  })

  const handleSendTelegram = () => {
    if (!prediction) return
    setTelegramStatus('enviando')
    // Simular envío
    setTimeout(() => {
      setTelegramStatus('enviado')
      setMessageHistory(prev => [
        ...prev,
        {
          id: Date.now(),
          word: prediction.word,
          confidence: prediction.confidence,
          status: 'enviado',
          time: new Date().toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' }),
        },
      ])
      setTimeout(() => setTelegramStatus('pendiente'), 2000)
    }, 1500)
  }

  const handleSaveConfig = (newConfig) => {
    setConfig(newConfig)
  }

  return (
    <div className="app">
      <Header />
      <main className="main-content">
        <div className="grid-layout">
          <CameraPreview isActive={cameraActive} />
          <PredictionCard prediction={prediction} />
          <TelegramPanel 
            prediction={prediction}
            status={telegramStatus}
            onSend={handleSendTelegram}
            enabled={config.telegramEnabled}
          />
          <SignsList />
          <AdminPanel 
            config={config} 
            onSave={handleSaveConfig} 
          />
          <MessageHistory messages={messageHistory} />
        </div>
      </main>
    </div>
  )
}

export default App
