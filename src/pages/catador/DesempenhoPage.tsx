import { Trophy } from 'lucide-react'
import { Card } from '../../components/Card'
import { EstadoCarga } from '../../components/EstadoCarga'
import { PageHeading } from '../../components/PageHeading'
import { apiPainelCatador } from '../../lib/api'
import { comparadoComOntem, percentual } from '../../lib/format'
import { useCarregar } from '../../lib/useCarregar'

function ProgressRing({ value }: { value: number | null }) {
  const radius = 34
  const circumference = 2 * Math.PI * radius

  return (
    <div className="relative flex size-24 items-center justify-center">
      <svg viewBox="0 0 80 80" className="absolute inset-0 -rotate-90">
        <circle cx="40" cy="40" r={radius} fill="none" strokeWidth="8" className="stroke-brand-light" />
        <circle
          cx="40"
          cy="40"
          r={radius}
          fill="none"
          strokeWidth="8"
          strokeLinecap="round"
          className="stroke-brand"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - (value ?? 0) / 100)}
        />
      </svg>
      <span className="text-sm font-bold text-ink">{percentual(value)}</span>
    </div>
  )
}

export function DesempenhoPage() {
  const { dados: painel, erro, recarregar } = useCarregar(apiPainelCatador)

  if (!painel) return <EstadoCarga erro={erro} onTentar={recarregar} />

  // as barras mostram cada dia em relação ao melhor da semana
  const maior = Math.max(1, ...painel.week.map((d) => d.items))

  return (
    <div className="flex flex-col gap-4">
      <PageHeading title="Meu Desempenho" subtitle="Acompanhamento de metas e acertos" />

      <div className="grid grid-cols-2 gap-3">
        <Card>
          <p className="text-sm text-ink-muted">ITENS HOJE</p>
          <p className="mt-2 text-4xl font-extrabold text-brand">{painel.itemsToday}</p>
          <p className="mt-2 text-xs font-medium text-brand">{comparadoComOntem(painel.itemsToday, painel.itemsYesterday)}</p>
        </Card>

        <Card className="flex flex-col items-center">
          <p className="text-sm text-ink-muted">TAXA DE ACERTO</p>
          <ProgressRing value={painel.accuracy} />
        </Card>
      </div>

      <Card>
        <p className="font-extrabold text-ink">Atividade Semanal</p>
        <div className="mt-4 flex justify-between px-1">
          {painel.week.map((d, i) => (
            <div key={i} className="flex flex-col items-center gap-2">
              <div className="flex h-24 w-4 items-end rounded-full bg-brand-light" title={`${d.items} itens`}>
                <div className="w-full rounded-full bg-brand" style={{ height: `${(d.items / maior) * 100}%` }} />
              </div>
              <span className="text-xs text-ink-muted">{d.day}</span>
            </div>
          ))}
        </div>
      </Card>

      {painel.streakDays >= 2 && (
        <div className="flex items-center gap-4 rounded-2xl border border-gold/30 bg-offline-bg p-4">
          <span className="flex size-14 shrink-0 items-center justify-center rounded-full bg-gold text-white">
            <Trophy size={26} />
          </span>
          <div>
            <p className="font-extrabold text-offline">Super Catador</p>
            <p className="text-sm text-offline">Você registrou triagens por {painel.streakDays} dias seguidos!</p>
          </div>
        </div>
      )}
    </div>
  )
}
