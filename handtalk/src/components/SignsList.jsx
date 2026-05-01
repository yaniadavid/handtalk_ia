import { useEffect, useState } from "react";
import { getModelSigns } from "../services/signsApi";
import "./SignsList.css";

function SignsList() {
  const [signs, setSigns] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const data = await getModelSigns();
        if (!cancelled) {
          setSigns(data.filter((s) => !s.deleted));
        }
      } catch {
        // silencioso — si el API no responde, no mostramos nada
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();

    // Refresca cada 30s para capturar señas recién entrenadas
    const interval = setInterval(load, 30_000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  return (
    <div className="card signs-card">
      <div className="card-title">Señas disponibles</div>

      {loading ? (
        <p className="signs-loading">Cargando señas...</p>
      ) : signs.length === 0 ? (
        <p className="signs-loading">No hay señas disponibles.</p>
      ) : (
        <div className="signs-list">
          {signs.map((sign) => (
            <div key={sign.name} className="sign-item">
              <span className="sign-name">{sign.name}</span>
              {sign.source === "extra" && (
                <span className="sign-badge-new">nuevo</span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default SignsList;
