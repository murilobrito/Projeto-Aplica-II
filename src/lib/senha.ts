// Mesma regra do back (app/security.py): o back confere de novo, aqui é só para avisar cedo.
export function erroDeSenha(senha: string): string | null {
  if (senha.length < 8) return 'A nova senha precisa ter pelo menos 8 caracteres'
  if (!/[A-Za-z]/.test(senha) || !/\d/.test(senha)) return 'A nova senha precisa ter letras e números'
  return null
}
