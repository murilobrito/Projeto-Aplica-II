import { Navigate, useNavigate } from 'react-router'
import { KeyRound } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { destinoDe } from '../auth/roles'
import { Button } from '../components/Button'
import { Card } from '../components/Card'
import { TrocarSenhaForm } from '../components/TrocarSenhaForm'

// Primeiro acesso: a senha provisória só serve para chegar aqui.
export function TrocarSenhaPage() {
  const { user, logout, recarregarUsuario } = useAuth()
  const navigate = useNavigate()

  if (!user) return <Navigate to="/login" replace />
  if (!user.precisaTrocarSenha) return <Navigate to={destinoDe(user)} replace />

  async function aoTrocar() {
    const atualizado = await recarregarUsuario()
    navigate(destinoDe(atualizado), { replace: true })
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-6 p-6">
      <div className="flex flex-col items-center gap-3 text-center">
        <span className="flex size-16 items-center justify-center rounded-full bg-brand text-white">
          <KeyRound size={30} />
        </span>
        <h1 className="text-2xl font-extrabold text-ink">Crie a sua senha</h1>
        <p className="text-ink-muted">
          Olá, {user.name.split(' ')[0]}. Você entrou com uma senha provisória; escolha uma só sua para continuar.
        </p>
      </div>

      <Card className="p-5">
        <TrocarSenhaForm rotuloAtual="Senha provisória" aoTrocar={aoTrocar} />
      </Card>

      <Button variant="secondary" fullWidth onClick={logout}>
        Sair
      </Button>
    </main>
  )
}
