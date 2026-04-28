import { useState, useEffect } from 'react'
import Header from './components/Header'
import CameraPreview from './components/CameraPreview'
import PredictionCard from './components/PredictionCard'
import TelegramPanel from './components/TelegramPanel'
import AdminPanel from './components/AdminPanel'
import SignsList from './components/SignsList'
import MessageHistory from './components/MessageHistory'
import { predecirSena } from './services/api' // Importacion de servicio de conexión

function App() {
  const [cameraActive] = useState(true)
  const [prediction, setPrediction] = useState(null)
  const [messageHistory, setMessageHistory] = useState([
    { id: 1, word: 'Hola', confidence: 95, status: 'enviado', time: '10:30' },
    { id: 2, word: 'Gracias', confidence: 88, status: 'enviado', time: '10:32' },
  ])
  const [config, setConfig] = useState({
    threshold: 70,
    telegramEnabled: true,
    messageFormat: 'Seña detectada: {palabra}',
  })

  const handleSaveConfig = (newConfig) => {
    setConfig(newConfig)
  }

  //temp
  // MediaPipe aquí.
  // simulacion automática cada 5 segundos
  useEffect(() => {
    const intervaloPrueba = setInterval(async () => {
      // Creamos un array de 63 landmarks como pide backend.
      const mockLandmarks = new Array(63).fill(0.0).map(() => Math.random() * 0.5);
      
      const resultadoAPI = await predecirSena(mockLandmarks);
      
      if (resultadoAPI) {
        // Actualizamos el estado de la vista
        setPrediction({ 
          word: resultadoAPI.word, 
          confidence: resultadoAPI.confidence 
        });
      }
    }, 5000);

    return () => clearInterval(intervaloPrueba);
  }, []);

  return (
    <div className="app">
      <Header />
      <main className="main-content">
        <div className="grid-layout">
          <CameraPreview isActive={cameraActive} />
          <PredictionCard prediction={prediction} />
          <TelegramPanel 
            prediction={prediction}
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
