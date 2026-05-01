const API_URL = "http://localhost:8000/api/model/predict";

/**
 * Función para llamar al backend de Machine Learning y obtener la predicción
 * a partir de los landmarks.
 *
 * @param {Array<number>} landmarks 
 * @returns {Promise<Object|null>} 
 */
export async function predecirSena(landmarks) {
  try {
    console.log("Landmarks:", landmarks.slice(0, 6));
    const respuesta = await fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      // Backend espera: class PredictRequest(BaseModel): landmarks: list[float]
    
      body: JSON.stringify({ landmarks: landmarks }),
    });

    if (!respuesta.ok) {
      throw new Error(`Error del servidor: ${respuesta.status}`);
    }

    const datos = await respuesta.json();
    
    // Convertimos la respuesta del backend a formato visual
    return {
      word: datos.label || "", 
      confidence: datos.confidence ? Math.round(datos.confidence * 100) : 0, 
      accepted: datos.accepted,
      all_probs: datos.all_probs
    };

  } catch (error) {
    console.error("Error al comunicarse con la API de predicción:", error);
    return null; //null si hubo error
  }
  
}
