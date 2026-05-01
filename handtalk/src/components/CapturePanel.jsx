import { useEffect, useRef, useState } from "react";
import { HandLandmarker, FilesetResolver } from "@mediapipe/tasks-vision";
import "./CapturePanel.css";

const TARGET_SAMPLES = 500;
const CAPTURE_INTERVAL_MS = 80; // captura cada 80ms = ~12 muestras/seg

export default function CapturePanel({ onDone, onCancel }) {
  const videoRef   = useRef(null);
  const streamRef  = useRef(null);
  const landmarkerRef = useRef(null);
  const samplesRef = useRef([]);
  const captureRef = useRef(null); // interval id
  const rafRef     = useRef(null);

  const [status, setStatus]   = useState("init"); // init | ready | capturing | done | error
  const [count, setCount]     = useState(0);
  const [errorMsg, setErrorMsg] = useState("");

  // ── Inicialización ────────────────────────────────────────────────────────

  useEffect(() => {
    let active = true;

    async function init() {
      try {
        const vision = await FilesetResolver.forVisionTasks(
          "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm"
        );
        const landmarker = await HandLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath:
              "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
            delegate: "GPU",
          },
          runningMode: "VIDEO",
          numHands: 1,
        });
        if (!active) return;
        landmarkerRef.current = landmarker;

        const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" }, audio: false });
        if (!active) { stream.getTracks().forEach(t => t.stop()); return; }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }
        setStatus("ready");
      } catch (err) {
        if (!active) return;
        setErrorMsg("No se pudo iniciar la cámara o MediaPipe: " + err.message);
        setStatus("error");
      }
    }

    init();
    return () => {
      active = false;
      cleanup();
    };
  }, []);

  function cleanup() {
    if (captureRef.current) clearInterval(captureRef.current);
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    if (streamRef.current) streamRef.current.getTracks().forEach(t => t.stop());
  }

  // ── Captura ───────────────────────────────────────────────────────────────

  function startCapture() {
    setStatus("capturing");
    samplesRef.current = [];
    setCount(0);

    captureRef.current = setInterval(() => {
      const video = videoRef.current;
      const lm = landmarkerRef.current;
      if (!video || !lm || video.readyState < 2) return;

      const results = lm.detectForVideo(video, performance.now());
      if (!results.landmarks?.length) return;

      const hand = results.landmarks[0];
      const minX = Math.min(...hand.map(p => p.x));
      const minY = Math.min(...hand.map(p => p.y));

      const flat = [];
      for (const p of hand) {
        flat.push(p.x - minX, p.y - minY, p.z);
      }

      samplesRef.current.push(flat);
      const total = samplesRef.current.length;
      setCount(total);

      if (total >= TARGET_SAMPLES) {
        stopCapture();
      }
    }, CAPTURE_INTERVAL_MS);
  }

  function stopCapture() {
    if (captureRef.current) {
      clearInterval(captureRef.current);
      captureRef.current = null;
    }
    setStatus("done");
  }

  function handleConfirm() {
    cleanup();
    onDone(samplesRef.current);
  }

  function handleCancel() {
    cleanup();
    onCancel();
  }

  // ── UI ────────────────────────────────────────────────────────────────────

  const pct = Math.min(100, Math.round((count / TARGET_SAMPLES) * 100));
  const enough = count >= 30;

  return (
    <div className="capture-panel">
      <div className="capture-video-wrap">
        <video
          ref={videoRef}
          className="capture-video"
          autoPlay
          playsInline
          muted
          style={{ transform: "scaleX(-1)" }}
        />
        {status === "init" && (
          <div className="capture-overlay">Iniciando cámara...</div>
        )}
        {status === "error" && (
          <div className="capture-overlay capture-overlay--error">{errorMsg}</div>
        )}
        {status === "capturing" && (
          <div className="capture-badge">Capturando...</div>
        )}
      </div>

      <div className="capture-progress-wrap">
        <div className="capture-progress-bar">
          <div className="capture-progress-fill" style={{ width: `${pct}%` }} />
        </div>
        <span className="capture-count">{count} / {TARGET_SAMPLES} muestras</span>
      </div>

      <p className="capture-hint">
        {status === "ready" && "Haz la seña frente a la cámara y presiona Iniciar."}
        {status === "capturing" && "Mantén la seña. Varía levemente la posición para mayor robustez."}
        {status === "done" && `¡Listo! ${count} muestras capturadas.`}
      </p>

      <div className="capture-actions">
        <button className="btn btn-secondary" onClick={handleCancel}>
          Cancelar
        </button>

        {status === "ready" && (
          <button className="btn btn-primary" onClick={startCapture}>
            Iniciar captura
          </button>
        )}

        {status === "capturing" && (
          <button className="btn btn-secondary" onClick={stopCapture} disabled={!enough}>
            {enough ? "Detener y continuar" : `Mín. 30 muestras (${count})`}
          </button>
        )}

        {status === "done" && (
          <button className="btn btn-success" onClick={handleConfirm}>
            Entrenar con {count} muestras
          </button>
        )}
      </div>
    </div>
  );
}
