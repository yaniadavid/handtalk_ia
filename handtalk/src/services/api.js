const API_URL = "https://136.119.160.52.nip.io/api/model/predict";

export async function predecirSena(landmarks) {
  try {
    const respuesta = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ landmarks }),
    });

    if (!respuesta.ok) throw new Error(`Error del servidor: ${respuesta.status}`);

    const datos = await respuesta.json();

    if (datos.accepted) {
      return {
        word: datos.label,
        confidence: parseFloat((datos.confidence * 100).toFixed(2)),
        accepted: true,
        all_probs: datos.all_probs
      };
    }

    return null;

  } catch (error) {
    console.error("Error al comunicarse con la API de predicción:", error);
    return null;
  }
}