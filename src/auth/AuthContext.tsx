import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import {
  ApiError,
  apiAtualizarPerfil,
  apiLogin,
  apiLogout,
  apiMe,
  getToken,
  setAoExpirarSessao,
  setRefreshToken,
  setToken,
} from '../lib/api'
import { type User } from '../lib/dominio'

const STORAGE_KEY = 'ecotriall:user:v2'

type PerfilPatch = { name?: string; email?: string; phone?: string }

type AuthState = {
  user: User | null
  login: (identifier: string, password: string) => Promise<User>
  logout: () => void
  atualizarPerfil: (patch: PerfilPatch) => Promise<User>
  recarregarUsuario: () => Promise<User>
}

const AuthContext = createContext<AuthState | null>(null)

function loadUser(): User | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as User) : null
  } catch {
    return null
  }
}

function saveUser(user: User | null) {
  try {
    if (user) localStorage.setItem(STORAGE_KEY, JSON.stringify(user))
    else localStorage.removeItem(STORAGE_KEY)
  } catch {
    // sem localStorage (aba privada etc.): a sessão só dura até recarregar a página
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(loadUser)

  // "identifier" pode ser o e-mail OU o ID de usuário
  async function login(identifier: string, password: string) {
    const { user: autenticado, token, refreshToken } = await apiLogin(identifier, password)
    setToken(token)
    setRefreshToken(refreshToken ?? null)
    saveUser(autenticado)
    setUser(autenticado)
    return autenticado
  }

  // Limpa só o que está neste navegador (usado também quando o back já derrubou a sessão).
  function encerrarSessao() {
    setToken(null)
    setRefreshToken(null)
    saveUser(null)
    setUser(null)
  }

  function logout() {
    apiLogout().catch(() => {}) // a requisição sai com o token atual antes de ele ser apagado
    encerrarSessao()
  }

  // Atualiza os próprios dados de contato e reflete no app (sidebar, perfil).
  async function atualizarPerfil(patch: PerfilPatch) {
    const atual = await apiAtualizarPerfil(patch)
    saveUser(atual)
    setUser(atual)
    return atual
  }

  async function recarregarUsuario() {
    const atual = await apiMe()
    saveUser(atual)
    setUser(atual)
    return atual
  }

  // Não basta confiar no que ficou salvo no navegador: ao abrir o app, pergunta ao back
  // se a sessão ainda vale. Se não valer (token vencido, usuário inativado), desloga.
  useEffect(() => {
    setAoExpirarSessao(encerrarSessao)
    if (loadUser()) {
      if (!getToken()) {
        encerrarSessao()
      } else {
        recarregarUsuario().catch((e) => {
          // back fora do ar não derruba a sessão; só 401 (já tratado em api.ts)
          if (e instanceof ApiError && e.status === 401) encerrarSessao()
        })
      }
    }
    return () => setAoExpirarSessao(null)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <AuthContext.Provider value={{ user, login, logout, atualizarPerfil, recarregarUsuario }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth precisa estar dentro de <AuthProvider>')
  return ctx
}
