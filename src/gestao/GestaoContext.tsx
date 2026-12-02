import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import type { Role } from '../auth/roles'
import {
  apiAtualizarBasePrice,
  apiAtualizarCooperativa,
  apiAtualizarItem,
  apiAtualizarUsuario,
  apiCategorias,
  apiCooperativa,
  apiCriarDispositivo,
  apiCriarUsuario,
  apiDispositivos,
  apiUsuarios,
  apiVincular,
  type UsuarioCriado,
} from '../lib/api'
import type { Category, Coop, CoopUser, Device, Item } from '../lib/dominio'

export type NewUser = { name: string; role: Role; email?: string; phone: string; deviceId?: number | null }

type Aviso = { texto: string; tipo: 'ok' | 'erro'; id: number }

type Carga = { estado: 'carregando' | 'erro' | 'pronto'; erro: string | null; recarregar: () => void }

type GestaoState = {
  devices: Device[]
  users: CoopUser[]
  categories: Category[]
  coop: Coop
  carga: Carga
  aviso: Aviso | null
  assignDevice: (deviceId: number, catadorId: string | null) => void
  addDevice: (name: string, location: string) => Promise<void>
  addUser: (data: NewUser) => Promise<UsuarioCriado>
  setUserActive: (id: string, active: boolean) => void
  updateItem: (categoryId: string, itemId: string, patch: Partial<Pick<Item, 'price' | 'minConfidence' | 'active'>>) => void
  setBasePrice: (categoryId: string, price: number) => void
  updateCoop: (patch: Partial<Coop>) => void
}

const GestaoContext = createContext<GestaoState | null>(null)

// IDs automáticos: catadores 1xxx, gerente/coordenador 0xxx
export function nextUserId(users: CoopUser[], role: Role): string {
  const isCatador = role === 'catador'
  const numbers = users
    .map((u) => Number(u.id.replace('RV-', '')))
    .filter((n) => (isCatador ? n >= 1000 : n < 1000))
  const next = numbers.length ? Math.max(...numbers) + 1 : isCatador ? 1000 : 1
  return `RV-${String(next).padStart(4, '0')}`
}

export function GestaoProvider({ children }: { children: ReactNode }) {
  const [devices, setDevices] = useState<Device[]>([])
  const [users, setUsers] = useState<CoopUser[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [coop, setCoop] = useState<Coop>({ razao: '', cnpj: '', endereco: '' })
  const [aviso, setAviso] = useState<Aviso | null>(null)
  const [estado, setEstado] = useState<Carga['estado']>('carregando')
  const [erro, setErro] = useState<string | null>(null)
  const [rodada, setRodada] = useState(0)

  const salvo = () => setAviso({ texto: 'Alterações salvas', tipo: 'ok', id: Date.now() })
  const falhou = () => setAviso({ texto: 'Não foi possível salvar', tipo: 'erro', id: Date.now() })

  // As telas só abrem quando tudo chegou: sem número inventado enquanto o back responde.
  useEffect(() => {
    let ativo = true
    setEstado('carregando')
    Promise.all([apiDispositivos(), apiUsuarios(), apiCategorias(), apiCooperativa()])
      .then(([d, u, cat, co]) => {
        if (!ativo) return
        setDevices(d)
        setUsers(u)
        setCategories(cat)
        setCoop(co)
        setEstado('pronto')
      })
      .catch((e) => {
        if (!ativo) return
        setErro(e instanceof Error ? e.message : 'Erro ao carregar')
        setEstado('erro')
      })
    return () => {
      ativo = false
    }
  }, [rodada])

  // Um catador opera uma lixeira por vez: ao vincular, ele sai da anterior.
  function assignDevice(deviceId: number, catadorId: string | null) {
    setDevices((prev) =>
      prev.map((d) => {
        if (d.id === deviceId) return { ...d, catadorId }
        if (catadorId && d.catadorId === catadorId) return { ...d, catadorId: null }
        return d
      }),
    )
    apiVincular(deviceId, catadorId)
      .then((lista) => {
        setDevices(lista)
        salvo()
      })
      .catch(falhou)
  }

  async function addDevice(name: string, location: string): Promise<void> {
    try {
      const lista = await apiCriarDispositivo({ name, location })
      setDevices(lista)
      salvo()
    } catch (e) {
      falhou()
      throw e
    }
  }

  async function addUser(data: NewUser): Promise<UsuarioCriado> {
    try {
      const criado = await apiCriarUsuario({
        name: data.name,
        role: data.role,
        email: data.email,
        phone: data.phone,
        device_id: data.deviceId ?? null,
      })
      // a senha provisória é mostrada uma vez, na tela de criação, e não fica na lista
      const naLista: Partial<UsuarioCriado> = { ...criado }
      delete naLista.senhaProvisoria
      setUsers((prev) => [naLista as CoopUser, ...prev])
      if (data.role === 'catador' && data.deviceId) apiDispositivos().then(setDevices).catch(() => {})
      salvo()
      return criado
    } catch (e) {
      falhou()
      throw e
    }
  }

  function setUserActive(id: string, active: boolean) {
    setUsers((prev) => prev.map((u) => (u.id === id ? { ...u, active } : u)))
    if (!active) setDevices((prev) => prev.map((d) => (d.catadorId === id ? { ...d, catadorId: null } : d)))
    apiAtualizarUsuario(id, { active })
      .then((atualizado) => {
        setUsers((prev) => prev.map((u) => (u.id === id ? atualizado : u)))
        salvo()
      })
      .catch(falhou)
  }

  function updateItem(categoryId: string, itemId: string, patch: Partial<Pick<Item, 'price' | 'minConfidence' | 'active'>>) {
    setCategories((prev) =>
      prev.map((c) =>
        c.id !== categoryId
          ? c
          : { ...c, groups: c.groups.map((g) => ({ ...g, items: g.items.map((i) => (i.id === itemId ? { ...i, ...patch } : i)) })) },
      ),
    )
    apiAtualizarItem(itemId, patch).then(salvo).catch(falhou)
  }

  function setBasePrice(categoryId: string, price: number) {
    setCategories((prev) => prev.map((c) => (c.id === categoryId ? { ...c, basePrice: price } : c)))
    apiAtualizarBasePrice(categoryId, price).then(salvo).catch(falhou)
  }

  function updateCoop(patch: Partial<Coop>) {
    setCoop((prev) => ({ ...prev, ...patch }))
    apiAtualizarCooperativa(patch).then(salvo).catch(falhou)
  }

  return (
    <GestaoContext.Provider
      value={{
        devices,
        users,
        categories,
        coop,
        carga: { estado, erro, recarregar: () => setRodada((n) => n + 1) },
        aviso,
        assignDevice,
        addDevice,
        addUser,
        setUserActive,
        updateItem,
        setBasePrice,
        updateCoop,
      }}
    >
      {children}
    </GestaoContext.Provider>
  )
}

export function useGestao() {
  const ctx = useContext(GestaoContext)
  if (!ctx) throw new Error('useGestao precisa estar dentro de <GestaoProvider>')
  return ctx
}
