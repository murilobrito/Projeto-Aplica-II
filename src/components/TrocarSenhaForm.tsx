import { useState, type FormEvent } from 'react'
import { apiTrocarSenha } from '../lib/api'
import { erroDeSenha } from '../lib/senha'
import { Button } from './Button'
import { Input } from './Input'

type Props = {
  rotuloAtual?: string
  aoTrocar?: () => void | Promise<void>
}

export function TrocarSenhaForm({ rotuloAtual = 'Senha atual', aoTrocar }: Props) {
  const [atual, setAtual] = useState('')
  const [nova, setNova] = useState('')
  const [confirmacao, setConfirmacao] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [mensagem, setMensagem] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    const problema = erroDeSenha(nova) ?? (nova !== confirmacao ? 'A confirmação não é igual à nova senha' : null)
    if (problema) {
      setMensagem({ tipo: 'erro', texto: problema })
      return
    }
    setEnviando(true)
    try {
      await apiTrocarSenha(atual, nova)
      setAtual('')
      setNova('')
      setConfirmacao('')
      setMensagem({ tipo: 'ok', texto: 'Senha alterada com sucesso!' })
      await aoTrocar?.()
    } catch (err) {
      setMensagem({ tipo: 'erro', texto: err instanceof Error ? err.message : 'Não foi possível alterar a senha' })
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} className="flex flex-col gap-3">
      <Input label={rotuloAtual} name="currentPassword" type="password" autoComplete="current-password" value={atual} onChange={(e) => setAtual(e.target.value)} required />
      <Input label="Nova senha" name="newPassword" type="password" autoComplete="new-password" value={nova} onChange={(e) => setNova(e.target.value)} required />
      <Input label="Repita a nova senha" name="confirmPassword" type="password" autoComplete="new-password" value={confirmacao} onChange={(e) => setConfirmacao(e.target.value)} required />
      <p className="text-xs text-ink-muted">Use ao menos 8 caracteres, com letras e números.</p>
      {mensagem && (
        <p role="status" className={`text-sm font-medium ${mensagem.tipo === 'ok' ? 'text-brand' : 'text-offline'}`}>
          {mensagem.texto}
        </p>
      )}
      <Button type="submit" fullWidth disabled={enviando}>
        {enviando ? 'Salvando...' : 'Salvar senha'}
      </Button>
    </form>
  )
}
