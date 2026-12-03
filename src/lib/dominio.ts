// Formato dos dados que a API devolve. Os campos são os mesmos que o back monta em backend/app/routers.
import type { Role } from '../auth/roles'
import type { MaterialId } from './materials'

// ---------- Conta ----------
export type User = {
  name: string
  loginId: string // ID de usuário (todo usuário tem)
  email?: string | null // obrigatório no cadastro; contas antigas podem não ter
  phone?: string | null
  role: Role
  cooperativaId?: number | null // nulo para o admin (equipe EcoTriall)
  cooperativa?: string | null // nome da cooperativa, para exibir
  precisaTrocarSenha?: boolean // entrou com senha provisória
  criadoEm?: string | null // quando entrou no sistema (ISO)
}

// ---------- Captura ----------
export type Detection = {
  material: MaterialId
  title: string // nome do objeto (aparece em "+ 1 ...")
  description: string // legenda da tela de resultado
  confidence: 1 | 2 | 3 | 4 | 5 // bolinhas
  detectado?: boolean // false quando a IA não reconheceu nada (mostra "aproxime o item")
}

// ---------- Catador ----------
export type Periodo = 'hoje' | 'semana' | 'mes'

export type Classificacao = {
  id: number
  material: MaterialId
  item: string
  ago: string
  status: 'validado' | 'corrigido'
}

export type PainelCatador = {
  itemsToday: number
  itemsYesterday: number
  accuracy: number | null // % de itens sem correção nos últimos 30 dias; nulo sem itens
  streakDays: number
  week: { day: string; items: number }[] // os últimos 7 dias, terminando hoje
}

// ---------- Painel da cooperativa ----------
export type Kpi = {
  id: string
  label: string
  value: string
  delta: string
  highlight?: boolean
}

export type MixItem = { material: MaterialId; percent: number; kg: number }

export type CoopUser = {
  id: string // ID de usuário (login)
  name: string
  role: Role
  email?: string | null // obrigatório no cadastro; contas antigas podem não ter
  phone: string
  active: boolean // "excluir" = inativar (mantém o histórico)
  cooperativaId?: number | null
}

export type Device = {
  id: number
  name: string
  location: string
  active: boolean
  catadorId: string | null // quem opera (vínculo feito pelo gerente ou coordenador)
  battery: number // %
  signal: string
  lastActivity: string
  itemsToday: number
}

export const deviceShort = (d: Pick<Device, 'name'>) => d.name.replace('Inteligente ', '')

export type CatadorStats = {
  kg: number
  items: number
  accuracy: number | null // % de itens que NÃO precisaram de correção; nulo sem itens
  corrections: number
  weekKg: number[] // últimos 7 dias, terminando hoje
  weekDays: string[] // inicial do dia da semana de cada posição de weekKg
  mix: MixItem[]
}

export type Correction = {
  id: number
  device: string
  from: string
  to: string
  by: string
  confidence: number
  when: string
  ageDays: number // para os filtros Hoje / Semana / Mês
}

export type Coop = { razao: string; cnpj: string; endereco: string }

// ---------- Catálogo ----------
// Taxonomia: Categoria > Subtipo (grupo) > Variação. Id da variação = slug (ex.: plastico_pet_transparente).
// Novas classes exigem retreino do modelo de IA, por isso só a equipe EcoTriall (admin) cria.
// O gerente edita apenas: preço, confiança mínima e liga/desliga.
export type Item = {
  id: string // slug
  label: string
  price: number // R$/kg
  minConfidence: number // %
  active: boolean
  hard?: boolean // difícil de distinguir (IA erra mais)
}

export type Group = { id: string; label: string; items: Item[] }

export type Category = {
  id: Exclude<MaterialId, 'outros'>
  basePrice: number // usado na estimativa da Composição
  tag?: string
  groups: Group[]
}
