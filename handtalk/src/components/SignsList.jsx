import './SignsList.css'


// En SignsList.jsx
const availableSigns = [
  { id: 1, name: 'Hola', emoji: '' },
  { id: 2, name: 'Gracias', emoji: '' },
  { id: 3, name: 'Ayuda', emoji: '' },
  { id: 4, name: 'Sí', emoji: '' },
  { id: 5, name: 'No', emoji: '' },
]
function SignsList() {
  return (
    <div className="card signs-card">
      <div className="card-title">
        Señas disponibles
      </div>
      <div className="signs-list">
        {availableSigns.map(sign => (
          <div key={sign.id} className="sign-item">
            <span className="sign-emoji">{sign.emoji}</span>
            <span className="sign-name">{sign.name}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default SignsList
