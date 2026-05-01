import { useEffect, useRef, useState } from "react";
import { HandLandmarker, FilesetResolver } from "@mediapipe/tasks-vision";
import StatusBadge from "./StatusBadge";
import "./CameraPreview.css";

function CameraPreview({ isActive, onLandmarksUpdate,onToggle }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const requestRef = useRef(null);
  const handLandmarkerRef = useRef(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  // Cargar MediaPipe al montar el componente
  useEffect(() => {
    let active = true;
    const initMediaPipe = async () => {
      try {
        const vision = await FilesetResolver.forVisionTasks(
          "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm",
        );
        const handLandmarker = await HandLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath:
              "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
            delegate: "GPU",
          },
          runningMode: "VIDEO",
          numHands: 1,
        });
        if (active) {
          handLandmarkerRef.current = handLandmarker;
        }
      } catch (err) {
        console.error("Error cargando MediaPipe:", err);
      }
    };
    initMediaPipe();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const stopCurrentStream = () => {
      if (requestRef.current) {
        cancelAnimationFrame(requestRef.current);
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
      }
      if (videoRef.current) {
        videoRef.current.srcObject = null;
      }
    };

    let lastVideoTime = -1;
    const processFrame = () => {
      const video = videoRef.current;
      if (
        video &&
        handLandmarkerRef.current &&
        video.currentTime !== lastVideoTime
      ) {
        lastVideoTime = video.currentTime;
        const results = handLandmarkerRef.current.detectForVideo(
          video,
          performance.now(),
        );

        // Si detecta manos, pasa los landmarks a App.jsx
        if (results.landmarks && results.landmarks.length > 0) {
          const hand = results.landmarks[0];
          const xVals = hand.map(lm => lm.x);
          const yVals = hand.map(lm => lm.y);
          const minX = Math.min(...xVals);
          const minY = Math.min(...yVals);

          const flatLandmarks = [];
          for (let i = 0; i < hand.length; i++) {
            flatLandmarks.push(hand[i].x - minX, hand[i].y - minY, hand[i].z);
          }
          if (onLandmarksUpdate) {
            onLandmarksUpdate(flatLandmarks);
          }
        }
      }
      requestRef.current = requestAnimationFrame(processFrame);
    };

    const startCamera = async () => {
      if (!isActive) {
        stopCurrentStream();
        setIsLoading(false);
        setError("");
        return;
      }

      if (!navigator.mediaDevices?.getUserMedia) {
        setError("Tu navegador no soporta acceso a la camara.");
        setIsLoading(false);
        return;
      }

      setError("");
      setIsLoading(true);

      try {
        stopCurrentStream();

        const stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: "user",
          },
          audio: false,
        });

        streamRef.current = stream;

        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.onloadedmetadata = async () => {
            await videoRef.current.play();
            requestRef.current = requestAnimationFrame(processFrame);
          };
        }
      } catch (err) {
        const message =
          err?.name === "NotAllowedError"
            ? "Permiso de camara denegado. Habilitalo en el navegador."
            : err?.name === "NotFoundError"
              ? "No se encontro una camara disponible en este dispositivo."
              : "No fue posible iniciar la camara.";

        setError(message);
        stopCurrentStream();
      } finally {
        setIsLoading(false);
      }
    };

    startCamera();

    return () => {
      stopCurrentStream();
    };
  }, [isActive]);

  return (
    <div className="card camera-card">
      <div className="card-title">
        Cámara
        <StatusBadge status={isActive ? "activo" : "detenido"} />
      </div>
  
      <button onClick={onToggle} className="camera-toggle-btn"
         style={{ backgroundColor: isActive ? '#ef4444' : '#22c55e' }}>

        {isActive ? "⏹ Detener cámara" : "▶ Iniciar cámara"}
      </button>
      <div className="camera-container">
        <div className={`camera-preview ${isActive ? "active" : ""}`}>
          {isActive && !isLoading ? (
            <>
              <video
                ref={videoRef}
                className="camera-video"
                autoPlay
                playsInline
                muted
              />
              <div className="camera-live-badge">
                <div className="camera-indicator"></div>
                <span>En vivo</span>
              </div>
            </>
          ) : isLoading ? (
            <div className="camera-active">
              <div className="camera-indicator"></div>
              <span>Iniciando cámara...</span>
            </div>
          ) : (
            <div className="camera-inactive">
              <span className="camera-icon">📹</span>
              <span>Sin señal</span>
            </div>
          )}
        </div>
        {error ? <p className="camera-error">{error}</p> : null}
      </div>
    </div>
  );
}

export default CameraPreview;
