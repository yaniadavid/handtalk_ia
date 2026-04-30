import './StatusBadge.css'

function StatusBadge({ status }) {
  const statusConfig = {
    activo: { label: 'Activo', className: 'badge-success' },
    detenido: { label: 'Detenido', className: 'badge-secondary' },
    enviado: { label: 'Enviado', className: 'badge-success' },
    enviando: { label: 'Enviando', className: 'badge-warning' },
    pendiente: { label: 'Pendiente', className: 'badge-secondary' },
    error: { label: 'Error', className: 'badge-error' },
  }

  const config = statusConfig[status] || statusConfig.pendiente

  return (
    <span className={`badge ${config.className}`}>
      {config.label}
    </span>
  )
}

export default StatusBadge
