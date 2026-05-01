const BASE = "http://localhost:8000/api/signs";

export async function getSigns() {
  const res = await fetch(BASE);
  if (!res.ok) throw new Error("Error al obtener señas");
  return res.json();
}

export async function getSign(id) {
  const res = await fetch(`${BASE}/${id}`);
  if (!res.ok) throw new Error("Seña no encontrada");
  return res.json();
}

export async function createSign(data) {
  const res = await fetch(BASE, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 409) throw new Error("Ya existe una seña con ese nombre");
  if (!res.ok) throw new Error("Error al crear seña");
  return res.json();
}

export async function updateSign(id, data) {
  const res = await fetch(`${BASE}/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 404) throw new Error("Seña no encontrada");
  if (res.status === 409) throw new Error("Ya existe una seña con ese nombre");
  if (!res.ok) throw new Error("Error al actualizar seña");
  return res.json();
}

export async function deleteSign(id) {
  const res = await fetch(`${BASE}/${id}`, { method: "DELETE" });
  if (res.status === 404) throw new Error("Seña no encontrada");
  if (!res.ok) throw new Error("Error al eliminar seña");
}
