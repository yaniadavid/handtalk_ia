import './SignsList.css'


// En SignsList.jsx
const availableSigns = [
  { id: 1, name: 'Hola', emoji: '' },
  { id: 3, name: 'Ayuda', emoji: '' },
  { id: 4, name: 'Sí', emoji: '' },
  { id: 5, name: 'No', emoji: '' },
  { id: 6, name: 'A', emoji: '' },
  { id: 7, name: 'B', emoji: '' },
  { id: 8, name: 'C', emoji: '' },
  {id: 17, name: 'L', emoji: '' },
  {id: 19, name: 'N', emoji: '' },
  {id: 23, name: 'U', emoji: '' },
  {id: 24, name: 'V', emoji: '' },
  {id: 25, name: 'W', emoji: '' },
  {id: 26, name: 'X', emoji: '' },
  {id: 27, name: 'Y', emoji: '' },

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
