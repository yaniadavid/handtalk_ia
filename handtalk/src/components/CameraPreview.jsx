import { useEffect, useRef, useState } from 'react'
import StatusBadge from './StatusBadge'
import './CameraPreview.css'

function CameraPreview({ isActive }) {
  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const stopCurrentStream = () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop())
        streamRef.current = null
      }

      if (videoRef.current) {
        videoRef.current.srcObject = null
      }
    }

    const startCamera = async () => {
      if (!isActive) {
        stopCurrentStream()
        setIsLoading(false)
        setError('')
        return
      }

      if (!navigator.mediaDevices?.getUserMedia) {
        setError('Tu navegador no soporta acceso a la camara.')
        setIsLoading(false)
        return
      }

      setError('')
      setIsLoading(true)

      try {
        stopCurrentStream()

        const stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: 'user',
          },
          audio: false,
        })

        streamRef.current = stream

        if (videoRef.current) {
          videoRef.current.srcObject = stream
          await videoRef.current.play()
        }
      } catch (err) {
        const message =
          err?.name === 'NotAllowedError'
            ? 'Permiso de camara denegado. Habilitalo en el navegador.'
            : err?.name === 'NotFoundError'
              ? 'No se encontro una camara disponible en este dispositivo.'
              : 'No fue posible iniciar la camara.'

        setError(message)
        stopCurrentStream()
      } finally {
        setIsLoading(false)
      }
    }

    startCamera()

    return () => {
      stopCurrentStream()
    }
  }, [isActive])

  return (
    <div className="card camera-card">
      <div className="card-title">
        Cámara
        <StatusBadge status={isActive ? 'activo' : 'detenido'} />
      </div>
      <div className="camera-container">
        <div className={`camera-preview ${isActive ? 'active' : ''}`}>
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
  )
}

export default CameraPreview
