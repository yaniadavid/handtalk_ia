// Detecta señas simples por geometría de dedos
// usando los 63 floats de landmarks (raw, sin normalizar)

function estaExtendido(landmarks, punta, nudillo) {
  // Dedos verticales — punta más arriba (y menor) que el nudillo
  return landmarks[punta * 3 + 1] < landmarks[nudillo * 3 + 1];
}

function estaExtendidoHorizontal(landmarks, punta, nudillo) {
  // Dedos horizontales — punta más lejos de muñeca en X que el nudillo
  const munecaX = landmarks[0 * 3];
  const puntaX = landmarks[punta * 3];
  const nudilloX = landmarks[nudillo * 3];
  return Math.abs(puntaX - munecaX) > Math.abs(nudilloX - munecaX);
}

function pulgarExtendido(landmarks) {
  return Math.abs(landmarks[4 * 3] - landmarks[2 * 3]) > 0.05;
}

function manoHorizontal(landmarks) {
  const diffX = Math.abs(landmarks[0 * 3] - landmarks[17 * 3]);
  const diffY = Math.abs(landmarks[0 * 3 + 1] - landmarks[17 * 3 + 1]);
  return diffX > diffY;
}

export function detectarManual(landmarks) {
  if (!landmarks || landmarks.length < 63) return null;

  // O — pulgar e índice formando círculo (detectar siempre, sin importar orientación)
  const pulgarPuntaX = landmarks[4 * 3];
  const pulgarPuntaY = landmarks[4 * 3 + 1];
  const indicePuntaX = landmarks[8 * 3];
  const indicePuntaY = landmarks[8 * 3 + 1];
  const distancia = Math.sqrt(
    (pulgarPuntaX - indicePuntaX) ** 2 +
    (pulgarPuntaY - indicePuntaY) ** 2
  );
  const medioV  = estaExtendido(landmarks, 12, 10);
  const anularV = estaExtendido(landmarks, 16, 14);
  const meniqueV = estaExtendido(landmarks, 20, 18);
  if (distancia < 0.06 && !medioV && !anularV && !meniqueV) return "O";

  // Señas horizontales — solo si la mano está de lado
  const esHorizontal = manoHorizontal(landmarks);
  if (!esHorizontal) return null;

  const indiceH  = estaExtendidoHorizontal(landmarks, 8, 6);
  const medioH   = estaExtendidoHorizontal(landmarks, 12, 10);
  const anularH  = estaExtendidoHorizontal(landmarks, 16, 14);
  const meniqueH = estaExtendidoHorizontal(landmarks, 20, 18);
  const pulgar   = pulgarExtendido(landmarks);

  console.log('Mano horizontal - Dedos:', { pulgar, indiceH, medioH, anularH, meniqueH });

  // D — solo índice horizontal
  if (indiceH && !medioH && !anularH && !meniqueH) return "D";

  // I — solo meñique horizontal
  if (meniqueH && !indiceH && !medioH && !anularH) return "I";

  // E — índice y medio horizontales, pulgar doblado
  // (B tiene todos los dedos extendidos, E solo índice y medio)
  if (indiceH && medioH && !anularH && !meniqueH && !pulgar) return "E";

  return null;
}