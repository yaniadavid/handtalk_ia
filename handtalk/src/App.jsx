import { useState, useEffect, useRef } from "react";
import Header from "./components/Header";
import CameraPreview from "./components/CameraPreview";
import PredictionCard from "./components/PredictionCard";
import TelegramPanel from "./components/TelegramPanel";
import AdminPanel from "./components/AdminPanel";
import SignsList from "./components/SignsList";
import MessageHistory from "./components/MessageHistory";
import SignsCrud from "./components/SignsCrud";
import { predecirSena } from "./services/api";

function App() {
  const [activeTab, setActiveTab] = useState("prediccion");
  const [cameraActive, setCameraActive] = useState(true);
  const [prediction, setPrediction] = useState(null);
  const [messageHistory, setMessageHistory] = useState(() => {
    const saved = localStorage.getItem("handtalk-history");
    return saved ? JSON.parse(saved) : [];
  });
  const [config, setConfig] = useState({
    threshold: 70,
    telegramEnabled: true,
    messageFormat: "Seña detectada: {palabra}",
  });

  // Refs para landmarks — normalized para el modelo, raw para reglas manuales
  const latestLandmarks = useRef(null);


  const handleLandmarksUpdate = (normalized, raw) => {
    latestLandmarks.current = normalized;
  };
  // ← aquí, después de handleLandmarksUpdate
  useEffect(() => {
    if (!cameraActive) {
      setPrediction(null);
      latestLandmarks.current = null;
    }
  }, [cameraActive]);
  const handleSaveConfig = (newConfig) => {
    setConfig(newConfig);
  };

  const handleMessageSent = (text, confidence) => {
    const newEntry = {
      id: Date.now(),
      word: text,
      confidence,
      status: "enviado",
      time: new Date().toLocaleTimeString("es-GT", {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };
    setMessageHistory((prev) => {
      const updated = [newEntry, ...prev].slice(0, 20);
      localStorage.setItem("handtalk-history", JSON.stringify(updated));
      return updated;
    });
  };

  // Predecir periódicamente
  useEffect(() => {
    const intervaloPrediccion = setInterval(async () => {
      if (latestLandmarks.current) {
        try {
          const resultadoAPI = await predecirSena(
            latestLandmarks.current,
         // pasamos raw también
          );
          if (resultadoAPI && resultadoAPI.confidence >= config.threshold) {
            setPrediction({
              word: resultadoAPI.word,
              confidence: resultadoAPI.confidence,
            });
          }
        } catch (error) {
          console.error("Error consultando la API:", error);
        }
      }
    }, 1500);

    return () => clearInterval(intervaloPrediccion);
  }, [config.threshold]);

  return (
    <div className="app">
      <Header />

      <div className="tab-bar">
        <button
          className={`tab-btn ${activeTab === "prediccion" ? "tab-btn--active" : ""}`}
          onClick={() => setActiveTab("prediccion")}
        >
          Predicción
        </button>
        <button
          className={`tab-btn ${activeTab === "senas" ? "tab-btn--active" : ""}`}
          onClick={() => setActiveTab("senas")}
        >
          Gestión de Señas
        </button>
      </div>

      <main className="main-content">
        {activeTab === "prediccion" ? (
          <div className="grid-layout">
            <CameraPreview
              isActive={cameraActive}
              onLandmarksUpdate={handleLandmarksUpdate}
              onToggle={() => setCameraActive(!cameraActive)}
            />
            <PredictionCard prediction={prediction} />
            <TelegramPanel
              prediction={prediction}
              enabled={
                config.telegramEnabled &&
                (!prediction || prediction.confidence >= config.threshold)
              }
              onMessageSent={handleMessageSent}
              messageFormat={config.messageFormat}
            />
            <SignsList />
            <AdminPanel config={config} onSave={handleSaveConfig} />
            <MessageHistory messages={messageHistory} />
          </div>
        ) : (
          <SignsCrud />
        )}
      </main>
    </div>
  );
}

export default App;
