const BASE_CATALOG = "http://localhost:8000/api/signs";
const BASE_TRAIN   = "http://localhost:8000/api/train";

// ── Catálogo (metadata) ───────────────────────────────────────────────────────

export async function getCatalog() {
  const res = await fetch(BASE_CATALOG);
  if (!res.ok) throw new Error("Error al obtener catálogo");
  return res.json(); // [{ id, name, description, category, created_at, updated_at }]
}

export async function createCatalogEntry(data) {
  const res = await fetch(BASE_CATALOG, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 409) throw new Error("Ya existe una seña con ese nombre");
  if (!res.ok) throw new Error("Error al crear seña en catálogo");
  return res.json();
}

export async function updateCatalogEntry(id, data) {
  const res = await fetch(`${BASE_CATALOG}/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Error al actualizar seña");
  return res.json();
}

export async function deleteCatalogEntry(id) {
  const res = await fetch(`${BASE_CATALOG}/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Error al eliminar entrada del catálogo");
}

// ── Modelo (clases reales) ────────────────────────────────────────────────────

export async function getModelSigns() {
  const res = await fetch(`${BASE_TRAIN}/signs`);
  if (!res.ok) throw new Error("Error al obtener señas del modelo");
  return res.json(); // [{ name, samples, source, deleted }]
}

export async function trainSign(name, samples) {
  const res = await fetch(`${BASE_TRAIN}/sign`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, samples }),
  });
  if (!res.ok) throw new Error("Error al iniciar entrenamiento");
  return res.json();
}

export async function deleteModelSign(name) {
  const res = await fetch(`${BASE_TRAIN}/sign/${encodeURIComponent(name)}`, {
    method: "DELETE",
  });
  if (res.status === 404) throw new Error(`La seña '${name}' no existe en el modelo`);
  if (!res.ok) throw new Error("Error al eliminar seña del modelo");
  return res.json();
}

export async function restoreModelSign(name) {
  const res = await fetch(`${BASE_TRAIN}/sign/${encodeURIComponent(name)}/restore`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Error al restaurar seña");
  return res.json();
}

export async function getTrainingStatus() {
  const res = await fetch(`${BASE_TRAIN}/status`);
  if (!res.ok) throw new Error("Error al obtener estado");
  return res.json(); // { state, message, classes, started_at, finished_at }
}

export async function resetToOriginal() {
  const res = await fetch(`${BASE_TRAIN}/reset`, { method: "POST" });
  if (res.status === 409) throw new Error("Ya hay un entrenamiento en curso.");
  if (!res.ok) throw new Error("Error al iniciar el reset");
  return res.json();
}
