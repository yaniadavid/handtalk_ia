import { useState, useEffect, useCallback, useRef } from "react";
import {
  getModelSigns,
  getCatalog,
  createCatalogEntry,
  updateCatalogEntry,
  deleteCatalogEntry,
  deleteModelSign,
  restoreModelSign,
  trainSign,
  getTrainingStatus,
  resetToOriginal,
} from "../services/signsApi";
import CapturePanel from "./CapturePanel";
import "./SignsCrud.css";

// ── Constantes ────────────────────────────────────────────────────────────────

const EMPTY_FORM = { name: "", description: "", category: "" };

// Pasos del modal de nueva seña
const STEP_FORM     = "form";
const STEP_CAPTURE  = "capture";
const STEP_TRAINING = "training";
const STEP_DONE     = "done";

// ── Helpers ───────────────────────────────────────────────────────────────────

function mergeSigns(modelSigns, catalog) {
  // Índice del catálogo por nombre (uppercase)
  const catByName = {};
  for (const entry of catalog) {
    catByName[entry.name.toUpperCase()] = entry;
  }
  return modelSigns.map(ms => ({
    ...ms,
    catalogEntry: catByName[ms.name] ?? null,
    description:  catByName[ms.name]?.description ?? "",
    category:     catByName[ms.name]?.category ?? "",
  }));
}

// ── Componente principal ──────────────────────────────────────────────────────

export default function SignsCrud() {
  const [signs, setSigns]     = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState("");

  // Modal nueva seña
  const [showNew, setShowNew]   = useState(false);
  const [newStep, setNewStep]   = useState(STEP_FORM);
  const [newForm, setNewForm]   = useState(EMPTY_FORM);
  const [newFormErr, setNewFormErr] = useState("");
  const [trainingMsg, setTrainingMsg] = useState("");
  const [trainingOk, setTrainingOk]  = useState(false);
  const pollRef = useRef(null);

  // Modal editar
  const [editingSign, setEditingSign]   = useState(null);
  const [editForm, setEditForm]         = useState(EMPTY_FORM);
  const [editError, setEditError]       = useState("");
  const [editSaving, setEditSaving]     = useState(false);

  // Modal eliminar
  const [deletingSign, setDeletingSign] = useState(null);
  const [deleting, setDeleting]         = useState(false);

  // Reset al modelo original
  const [showReset, setShowReset]   = useState(false);
  const [resetting, setResetting]   = useState(false);
  const [resetMsg, setResetMsg]     = useState("");

  // ── Carga ────────────────────────────────────────────────────────────────

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [model, catalog] = await Promise.all([getModelSigns(), getCatalog()]);
      setSigns(mergeSigns(model, catalog));
    } catch {
      setError("No se pudo cargar la lista. Verifica que el servidor esté activo.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  // ── Nueva seña ───────────────────────────────────────────────────────────

  function openNew() {
    setNewForm(EMPTY_FORM);
    setNewFormErr("");
    setNewStep(STEP_FORM);
    setTrainingMsg("");
    setTrainingOk(false);
    setShowNew(true);
  }

  function closeNew() {
    if (pollRef.current) clearInterval(pollRef.current);
    setShowNew(false);
  }

  function handleNewFormChange(e) {
    setNewForm(prev => ({ ...prev, [e.target.name]: e.target.value }));
  }

  function handleNewFormNext(e) {
    e.preventDefault();
    const name = newForm.name.trim().toUpperCase();
    if (!name) { setNewFormErr("El nombre es obligatorio."); return; }

    // Si la seña ya existe en el modelo (activa), mostrar error
    const exists = signs.find(s => s.name === name && !s.deleted);
    if (exists) {
      setNewFormErr(`La seña '${name}' ya existe en el modelo.`);
      return;
    }
    setNewFormErr("");
    setNewStep(STEP_CAPTURE);
  }

  async function handleCapturesDone(samples) {
    setNewStep(STEP_TRAINING);
    setTrainingMsg("Enviando muestras al servidor...");

    try {
      await trainSign(newForm.name.trim().toUpperCase(), samples);

      // Guardar metadata en catálogo si hay descripción o categoría
      const desc = newForm.description.trim();
      const cat  = newForm.category.trim();
      if (desc || cat) {
        try {
          await createCatalogEntry({
            name: newForm.name.trim().toUpperCase(),
            description: desc || null,
            category:    cat || null,
          });
        } catch { /* catálogo opcional, no bloquear */ }
      }

      setTrainingMsg("Entrenando modelo...");
      startPolling();
    } catch (err) {
      setTrainingMsg("Error: " + err.message);
    }
  }

  function startPolling() {
    pollRef.current = setInterval(async () => {
      try {
        const status = await getTrainingStatus();
        setTrainingMsg(status.message);
        if (status.state === "done") {
          clearInterval(pollRef.current);
          setTrainingOk(true);
          setNewStep(STEP_DONE);
          await load();
        } else if (status.state === "error") {
          clearInterval(pollRef.current);
          setTrainingMsg("Error: " + status.message);
        }
      } catch { /* continuar polling */ }
    }, 1500);
  }

  // ── Editar ───────────────────────────────────────────────────────────────

  function openEdit(sign) {
    setEditingSign(sign);
    setEditForm({ name: sign.name, description: sign.description, category: sign.category });
    setEditError("");
    setEditSaving(false);
  }

  function closeEdit() { setEditingSign(null); }

  async function handleEditSubmit(e) {
    e.preventDefault();
    setEditSaving(true);
    setEditError("");
    try {
      const payload = {
        description: editForm.description.trim() || null,
        category:    editForm.category.trim() || null,
      };
      if (editingSign.catalogEntry) {
        await updateCatalogEntry(editingSign.catalogEntry.id, payload);
      } else {
        await createCatalogEntry({ name: editingSign.name, ...payload });
      }
      await load();
      closeEdit();
    } catch (err) {
      setEditError(err.message);
    } finally {
      setEditSaving(false);
    }
  }

  // ── Eliminar ─────────────────────────────────────────────────────────────

  function openDelete(sign) { setDeletingSign(sign); }
  function closeDelete()    { setDeletingSign(null); }

  async function handleDelete() {
    if (!deletingSign) return;
    setDeleting(true);
    try {
      await deleteModelSign(deletingSign.name);
      if (deletingSign.catalogEntry) {
        await deleteCatalogEntry(deletingSign.catalogEntry.id).catch(() => {});
      }
      await load();
      closeDelete();
    } catch (err) {
      setError(err.message);
      closeDelete();
    } finally {
      setDeleting(false);
    }
  }

  // ── Reset al modelo original ──────────────────────────────────────────────

  async function handleReset() {
    setResetting(true);
    setResetMsg("Iniciando reset...");
    try {
      await resetToOriginal();
      setResetMsg("Reentrenando con dataset original...");
      const poll = setInterval(async () => {
        try {
          const s = await getTrainingStatus();
          setResetMsg(s.message);
          if (s.state === "done") {
            clearInterval(poll);
            setResetting(false);
            setShowReset(false);
            setResetMsg("");
            await load();
          } else if (s.state === "error") {
            clearInterval(poll);
            setResetting(false);
            setResetMsg("Error: " + s.message);
          }
        } catch { /* continuar */ }
      }, 1500);
    } catch (err) {
      setResetting(false);
      setResetMsg("Error: " + err.message);
    }
  }

  // ── Restaurar ─────────────────────────────────────────────────────────────

  async function handleRestore(sign) {
    try {
      await restoreModelSign(sign.name);
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  // ── Render ────────────────────────────────────────────────────────────────

  const active  = signs.filter(s => !s.deleted);
  const deleted = signs.filter(s => s.deleted);

  return (
    <div className="signs-crud">

      {/* Header */}
      <div className="signs-header">
        <div>
          <h2 className="signs-title">Gestión de Señas</h2>
          <p className="signs-subtitle">
            {loading ? "Cargando..." : `${active.length} activa${active.length !== 1 ? "s" : ""}${deleted.length ? ` · ${deleted.length} eliminada${deleted.length !== 1 ? "s" : ""}` : ""}`}
          </p>
        </div>
        <div className="signs-header-actions">
          <button className="btn btn-secondary" onClick={() => { setResetMsg(""); setShowReset(true); }}>
            Restaurar modelo original
          </button>
          <button className="btn btn-primary" onClick={openNew}>+ Nueva seña</button>
        </div>
      </div>

      {error && (
        <div className="signs-alert signs-alert--error">
          {error}
          <button className="signs-alert-close" onClick={() => setError("")}>✕</button>
        </div>
      )}

      {/* Tabla señas activas */}
      <div className="card">
        <div className="card-title">Señas del modelo</div>
        {loading ? (
          <div className="signs-empty">Cargando señas...</div>
        ) : active.length === 0 ? (
          <div className="signs-empty">
            <span className="signs-empty-icon">🤟</span>
            <p>No hay señas activas en el modelo.</p>
            <button className="btn btn-primary" onClick={openNew}>Entrenar primera seña</button>
          </div>
        ) : (
          <table className="signs-table">
            <thead>
              <tr>
                <th>Nombre</th>
                <th>Descripción</th>
                <th>Categoría</th>
                <th>Muestras</th>
                <th>Fuente</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {active.map(sign => (
                <tr key={sign.name}>
                  <td><span className="signs-name-badge">{sign.name}</span></td>
                  <td className="signs-cell-secondary">{sign.description || <span className="signs-empty-cell">—</span>}</td>
                  <td>{sign.category ? <span className="signs-category-badge">{sign.category}</span> : <span className="signs-empty-cell">—</span>}</td>
                  <td className="signs-cell-secondary">{sign.samples.toLocaleString()}</td>
                  <td>
                    <span className={`signs-source-badge signs-source-badge--${sign.source}`}>
                      {sign.source === "original" ? "Original" : sign.source === "extra" ? "Entrenada" : "Ambas"}
                    </span>
                  </td>
                  <td>
                    <div className="signs-actions">
                      <button className="btn btn-secondary signs-btn-sm" onClick={() => openEdit(sign)}>Editar</button>
                      <button className="btn btn-danger signs-btn-sm" onClick={() => openDelete(sign)}>Eliminar</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Tabla señas eliminadas */}
      {deleted.length > 0 && (
        <div className="card">
          <div className="card-title">Señas eliminadas</div>
          <table className="signs-table">
            <thead>
              <tr>
                <th>Nombre</th>
                <th>Fuente original</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {deleted.map(sign => (
                <tr key={sign.name} className="signs-row--deleted">
                  <td><span className="signs-name-badge signs-name-badge--deleted">{sign.name}</span></td>
                  <td className="signs-cell-secondary">{sign.samples.toLocaleString()} muestras</td>
                  <td>
                    <button className="btn btn-secondary signs-btn-sm" onClick={() => handleRestore(sign)}>
                      Restaurar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* ── Modal nueva seña ── */}
      {showNew && (
        <div className="modal-overlay" onClick={newStep === STEP_FORM ? closeNew : undefined}>
          <div className="modal modal--lg" onClick={e => e.stopPropagation()}>

            {/* Header con pasos */}
            <div className="modal-header">
              <div>
                <h3 className="modal-title">Nueva seña</h3>
                <div className="modal-steps">
                  <span className={`modal-step ${newStep === STEP_FORM ? "modal-step--active" : newStep !== STEP_FORM ? "modal-step--done" : ""}`}>1. Datos</span>
                  <span className="modal-step-sep">›</span>
                  <span className={`modal-step ${newStep === STEP_CAPTURE ? "modal-step--active" : (newStep === STEP_TRAINING || newStep === STEP_DONE) ? "modal-step--done" : ""}`}>2. Captura</span>
                  <span className="modal-step-sep">›</span>
                  <span className={`modal-step ${newStep === STEP_TRAINING || newStep === STEP_DONE ? "modal-step--active" : ""}`}>3. Entrenamiento</span>
                </div>
              </div>
              {(newStep === STEP_FORM || newStep === STEP_DONE) && (
                <button className="modal-close" onClick={closeNew}>✕</button>
              )}
            </div>

            <div className="modal-body">
              {/* Paso 1: formulario */}
              {newStep === STEP_FORM && (
                <form onSubmit={handleNewFormNext} className="modal-form">
                  <div className="form-group">
                    <label className="label" htmlFor="new-name">Nombre de la seña *</label>
                    <input id="new-name" name="name" className="input" value={newForm.name}
                      onChange={handleNewFormChange} placeholder="Ej: GRACIAS" autoFocus autoComplete="off" />
                  </div>
                  <div className="form-group">
                    <label className="label" htmlFor="new-desc">Descripción</label>
                    <textarea id="new-desc" name="description" className="input signs-textarea"
                      value={newForm.description} onChange={handleNewFormChange}
                      placeholder="Cómo realizar esta seña..." rows={2} />
                  </div>
                  <div className="form-group">
                    <label className="label" htmlFor="new-cat">Categoría</label>
                    <input id="new-cat" name="category" className="input" value={newForm.category}
                      onChange={handleNewFormChange} placeholder="Ej: Saludos, Números..." autoComplete="off" />
                  </div>
                  {newFormErr && <div className="signs-alert signs-alert--error">{newFormErr}</div>}
                  <div className="modal-footer">
                    <button type="button" className="btn btn-secondary" onClick={closeNew}>Cancelar</button>
                    <button type="submit" className="btn btn-primary">Siguiente: capturar →</button>
                  </div>
                </form>
              )}

              {/* Paso 2: captura */}
              {newStep === STEP_CAPTURE && (
                <>
                  <p className="capture-sign-label">
                    Capturando: <strong>{newForm.name.trim().toUpperCase()}</strong>
                  </p>
                  <CapturePanel
                    onDone={handleCapturesDone}
                    onCancel={() => setNewStep(STEP_FORM)}
                  />
                </>
              )}

              {/* Paso 3: entrenamiento */}
              {(newStep === STEP_TRAINING || newStep === STEP_DONE) && (
                <div className="training-status-wrap">
                  {newStep === STEP_TRAINING ? (
                    <>
                      <div className="training-spinner" />
                      <p className="training-msg">{trainingMsg}</p>
                    </>
                  ) : (
                    <>
                      <div className="training-done-icon">✓</div>
                      <p className="training-msg training-msg--ok">
                        Seña <strong>{newForm.name.trim().toUpperCase()}</strong> entrenada correctamente.
                      </p>
                      <button className="btn btn-primary" onClick={closeNew}>Cerrar</button>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ── Modal editar ── */}
      {editingSign && (
        <div className="modal-overlay" onClick={closeEdit}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Editar — {editingSign.name}</h3>
              <button className="modal-close" onClick={closeEdit}>✕</button>
            </div>
            <form onSubmit={handleEditSubmit} className="modal-body modal-form">
              <div className="form-group">
                <label className="label">Nombre</label>
                <input className="input" value={editingSign.name} disabled />
                <span className="form-hint">El nombre está fijado por el modelo.</span>
              </div>
              <div className="form-group">
                <label className="label" htmlFor="edit-desc">Descripción</label>
                <textarea id="edit-desc" name="description" className="input signs-textarea"
                  value={editForm.description}
                  onChange={e => setEditForm(p => ({ ...p, description: e.target.value }))}
                  placeholder="Cómo realizar esta seña..." rows={2} />
              </div>
              <div className="form-group">
                <label className="label" htmlFor="edit-cat">Categoría</label>
                <input id="edit-cat" name="category" className="input" value={editForm.category}
                  onChange={e => setEditForm(p => ({ ...p, category: e.target.value }))}
                  placeholder="Ej: Saludos, Números..." />
              </div>
              {editError && <div className="signs-alert signs-alert--error">{editError}</div>}
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={closeEdit} disabled={editSaving}>Cancelar</button>
                <button type="submit" className="btn btn-primary" disabled={editSaving}>
                  {editSaving ? "Guardando..." : "Guardar"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ── Modal reset ── */}
      {showReset && (
        <div className="modal-overlay" onClick={!resetting ? () => setShowReset(false) : undefined}>
          <div className="modal modal--sm" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Restaurar modelo original</h3>
              {!resetting && <button className="modal-close" onClick={() => setShowReset(false)}>✕</button>}
            </div>
            <div className="modal-body">
              {!resetting && !resetMsg ? (
                <>
                  <p className="signs-confirm-text">
                    Esto eliminará todas las señas entrenadas desde el CRUD y restaurará
                    el modelo a las <strong>13 clases originales</strong>.<br /><br />
                    Esta acción no se puede deshacer.
                  </p>
                  <div className="modal-footer">
                    <button className="btn btn-secondary" onClick={() => setShowReset(false)}>Cancelar</button>
                    <button className="btn btn-danger" onClick={handleReset}>Sí, restaurar</button>
                  </div>
                </>
              ) : (
                <div className="training-status-wrap">
                  {resetting
                    ? <><div className="training-spinner" /><p className="training-msg">{resetMsg}</p></>
                    : <><div className="training-done-icon" style={{ background: "var(--error)" }}>✓</div>
                        <p className="training-msg">{resetMsg}</p></>
                  }
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ── Modal confirmar eliminación ── */}
      {deletingSign && (
        <div className="modal-overlay" onClick={closeDelete}>
          <div className="modal modal--sm" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Eliminar seña</h3>
              <button className="modal-close" onClick={closeDelete}>✕</button>
            </div>
            <div className="modal-body">
              <p className="signs-confirm-text">
                ¿Eliminar <strong>{deletingSign.name}</strong> del modelo?
                {deletingSign.source === "original" && " Quedará marcada como eliminada pero sus datos originales se conservan (se puede restaurar)."}
                {deletingSign.source === "extra"    && " Sus muestras de entrenamiento se borrarán permanentemente."}
              </p>
              <div className="modal-footer">
                <button className="btn btn-secondary" onClick={closeDelete} disabled={deleting}>Cancelar</button>
                <button className="btn btn-danger" onClick={handleDelete} disabled={deleting}>
                  {deleting ? "Eliminando..." : "Sí, eliminar"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
