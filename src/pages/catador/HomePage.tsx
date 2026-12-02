import { Link } from 'react-router'
import { ChevronRight, CircleCheck, Clock, Flame, Medal, Recycle } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
import { Badge } from '../../components/Badge'
import { Card } from '../../components/Card'
import { EstadoCarga } from '../../components/EstadoCarga'
import { MaterialIcon } from '../../components/MaterialIcon'
import { apiDispositivos, apiHistorico, apiPainelCatador } from '../../lib/api'
import { comparadoComOntem, percentual } from '../../lib/format'
import { useCarregar } from '../../lib/useCarregar'

function greeting(date: Date) {
  const hour = date.getHours()
  if (hour < 12) return 'Bom dia'
  if (hour < 18) return 'Boa tarde'
  return 'Boa noite'
}

function formatToday(date: Date) {
  const weekday = date.toLocaleDateString('pt-BR', { weekday: 'long' })
  const dayMonth = date
    .toLocaleDateString('pt-BR', { day: 'numeric', month: 'short' })
    .replace(' de ', ' ')
    .replace('.', '')
  return `${weekday.charAt(0).toUpperCase()}${weekday.slice(1)}, ${dayMonth}`
}

export function HomePage() {
  const { user } = useAuth()
  const { dados, erro, recarregar } = useCarregar(async () => {
    const [painel, dispositivos, ultimas] = await Promise.all([apiPainelCatador(), apiDispositivos(), apiHistorico('mes')])
    return { painel, dispositivos, ultimas }
  })
  const now = new Date()
  const firstName = user?.name.split(' ')[0] ?? ''

  if (!dados) return <EstadoCarga erro={erro} onTentar={recarregar} />

  const { painel, dispositivos, ultimas } = dados
  const device = dispositivos.find((d) => d.catadorId === user?.loginId)

  return (
    <div className="flex flex-col gap-4">
      {/* Cartão de boas-vindas */}
      <section className="rounded-3xl bg-gradient-to-br from-brand to-[#1B5E20] p-5 text-white shadow-md">
        <p className="text-xs font-medium uppercase tracking-wide text-white/80">{user?.cooperativa ?? 'EcoTriall'}</p>
        <h1 className="mt-1 text-3xl font-extrabold">
          {greeting(now)}, {firstName}!
        </h1>
        <div className="mt-4 flex items-center justify-between border-t border-white/20 pt-3 text-sm">
          <span>Hoje • {formatToday(now)}</span>
          <span className="inline-flex items-center gap-1 rounded-full bg-black/20 px-3 py-1 text-xs font-bold">
            <Flame size={14} className="text-orange-300" />
            {painel.streakDays} {painel.streakDays === 1 ? 'dia' : 'dias'}
          </span>
        </div>
      </section>

      {/* Indicadores */}
      <div className="grid grid-cols-2 gap-3">
        <Card>
          <div className="flex items-center gap-2 text-sm text-ink-muted">
            <span className="flex size-8 items-center justify-center rounded-full bg-brand-light text-brand">
              <Recycle size={16} />
            </span>
            Triagem Hoje
          </div>
          <p className="mt-3 text-2xl font-extrabold text-ink">{painel.itemsToday} itens</p>
          <p className="mt-1 text-xs font-medium text-brand">{comparadoComOntem(painel.itemsToday, painel.itemsYesterday)}</p>
        </Card>

        <Card>
          <div className="flex items-center gap-2 text-sm text-ink-muted">
            <span className="flex size-8 items-center justify-center rounded-full bg-offline-bg text-offline">
              <Medal size={16} />
            </span>
            Precisão
          </div>
          <p className="mt-3 flex items-center gap-1.5 text-2xl font-extrabold text-ink">
            {percentual(painel.accuracy)}
            {painel.accuracy != null && <CircleCheck size={18} className="text-brand" />}
          </p>
          <p className="mt-1 text-xs text-ink-muted">
            {painel.accuracy == null ? 'Sem triagens nos últimos 30 dias' : 'Últimos 30 dias'}
          </p>
        </Card>
      </div>

      {/* Dispositivo vinculado */}
      <Card>
        <div className="flex items-center justify-between">
          <p className="text-xs font-bold uppercase tracking-wide text-ink-muted">Dispositivo vinculado</p>
          {device && (
            <Badge variant={device.active ? 'online' : 'offline'} dot>
              {device.active ? 'Online' : 'Offline'}
            </Badge>
          )}
        </div>
        <p className="mt-3 text-lg font-extrabold text-ink">{device?.name ?? 'Nenhum dispositivo vinculado'}</p>
        {device && (
          <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-muted">
            <Clock size={14} />
            Última atividade: {device.lastActivity}
          </p>
        )}
        <Link
          to="/catador/dispositivos"
          className="mt-4 flex items-center justify-center gap-1 rounded-xl border border-black/10 bg-surface py-3 text-sm font-bold text-brand"
        >
          Ver Meus Dispositivos
          <ChevronRight size={16} />
        </Link>
      </Card>

      {/* Últimas classificações */}
      <Card>
        <p className="text-xs font-bold uppercase tracking-wide text-ink-muted">Últimas classificações</p>
        {ultimas.length === 0 ? (
          <p className="mt-3 text-sm text-ink-muted">Você ainda não classificou nenhum item.</p>
        ) : (
          <ul className="mt-2 divide-y divide-black/5">
            {ultimas.slice(0, 3).map((c) => (
              <li key={c.id} className="flex items-center gap-3 py-3">
                <MaterialIcon material={c.material} className="size-11" />
                <div className="flex-1">
                  <p className="font-bold text-ink">{c.item}</p>
                  <p className="text-xs text-ink-muted">{c.ago}</p>
                </div>
                <Badge variant={c.status === 'validado' ? 'success' : 'warning'}>
                  {c.status === 'validado' ? 'Validado' : 'Corrigido'}
                </Badge>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}
