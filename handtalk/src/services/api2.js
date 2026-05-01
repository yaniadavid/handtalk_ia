import { detectarManual } from './handRules';

const API_URL = "http://localhost:8000/api/model/predict";

export async function predecirSena(landmarks, rawLandmarks) {
  try {
    const respuesta = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ landmarks: landmarks }),
    });

    if (!respuesta.ok) {
      throw new Error(`Error del servidor: ${respuesta.status}`);
    }

    const datos = await respuesta.json();
    console.log('Modelo:', datos.label, datos.confidence, datos.accepted);

    if (datos.accepted) {
      return {
        word: datos.label,
        confidence: Math.round(datos.confidence * 100),
        accepted: true,
        all_probs: datos.all_probs
      };
    }

    // Fallback a reglas manuales usando rawLandmarks
    const senaManual = detectarManual(rawLandmarks);
    console.log('Manual:', senaManual);
    if (senaManual) {
      return {
        word: senaManual,
        confidence: 85,
        accepted: true,
        all_probs: {}
      };
    }

    return null;

  } catch (error) {
    console.error("Error al comunicarse con la API de predicción:", error);
    return null;
  }
}