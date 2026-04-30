import { useState, useEffect, useRef } from "react";
import Header from "./components/Header";
import CameraPreview from "./components/CameraPreview";
import PredictionCard from "./components/PredictionCard";
import TelegramPanel from "./components/TelegramPanel";
import AdminPanel from "./components/AdminPanel";
import SignsList from "./components/SignsList";
import MessageHistory from "./components/MessageHistory";
import { predecirSena } from "./services/api"; // Importacion de servicio de conexión

function App() {
  const [cameraActive] = useState(true);
  const [prediction, setPrediction] = useState(null);
  const [messageHistory, setMessageHistory] = useState([
    { id: 1, word: "Hola", confidence: 95, status: "enviado", time: "10:30" },
    {
      id: 2,
      word: "Gracias",
      confidence: 88,
      status: "enviado",
      time: "10:32",
    },
  ]);
  const [config, setConfig] = useState({
    threshold: 70,
    telegramEnabled: true,
    messageFormat: "Seña detectada: {palabra}",
  });

  const handleSaveConfig = (newConfig) => {
    setConfig(newConfig);
  };

  // Ref para guardar los landmarks de la cámara sin provocar renders constantes
  const latestLandmarks = useRef(null);

  const handleLandmarksUpdate = (landmarks) => {
    latestLandmarks.current = landmarks;
  };

  // Predecir periódicamente en base a la última captura de la cámara
  useEffect(() => {
    const intervaloPrediccion = setInterval(async () => {
      if (latestLandmarks.current) {
        try {
          const resultadoAPI = await predecirSena(latestLandmarks.current);
          if (resultadoAPI) {
            setPrediction({
              word: resultadoAPI.word,
              confidence: resultadoAPI.confidence,
            });
          }
        } catch (error) {
          console.error("Error consultando la API:", error);
        }
      }
    }, 1500); // Cambiar predicción a cada 1.5 segundos para mayor fluidez

    return () => clearInterval(intervaloPrediccion);
  }, []);

  return (
    <div className="app">
      <Header />
      <main className="main-content">
        <div className="grid-layout">
          <CameraPreview
            isActive={cameraActive}
            onLandmarksUpdate={handleLandmarksUpdate}
          />
          <PredictionCard prediction={prediction} />
          <TelegramPanel
            prediction={prediction}
            enabled={config.telegramEnabled}
          />
          <SignsList />
          <AdminPanel config={config} onSave={handleSaveConfig} />
          <MessageHistory messages={messageHistory} />
        </div>
      </main>
    </div>
  );
}

export default App;
