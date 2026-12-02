import { useState } from 'react'
import { Badge } from '../../components/Badge'
import { Card } from '../../components/Card'
import { EstadoCarga } from '../../components/EstadoCarga'
import { FilterChips } from '../../components/FilterChips'
import { MaterialIcon } from '../../components/MaterialIcon'
import { PageHeading } from '../../components/PageHeading'
import { apiHistorico } from '../../lib/api'
import type { Periodo } from '../../lib/dominio'
import { MATERIALS } from '../../lib/materials'
import { useCarregar } from '../../lib/useCarregar'

const OPTIONS: { value: Periodo; label: string }[] = [
  { value: 'hoje', label: 'Hoje' },
  { value: 'semana', label: 'Esta Semana' },
  { value: 'mes', label: 'Este Mês' },
]

export function HistoricoPage() {
  const [period, setPeriod] = useState<Periodo>('hoje')
  const { dados: items, erro, recarregar } = useCarregar(() => apiHistorico(period), [period])

  return (
    <div>
      <PageHeading title="Histórico" subtitle="Itens classificados e validados" />
      <FilterChips options={OPTIONS} value={period} onChange={setPeriod} />

      <div className="mt-4">
        {!items ? (
          <EstadoCarga erro={erro} onTentar={recarregar} />
        ) : items.length === 0 ? (
          <p className="text-sm text-ink-muted">Nenhum item classificado neste período.</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {items.map((c) => (
              <li key={c.id}>
                <Card className="flex items-center gap-3">
                  <MaterialIcon material={c.material} />
                  <div className="flex-1">
                    <p className="font-bold text-ink">{MATERIALS[c.material].label}</p>
                    <p className="text-xs text-ink-muted">
                      {c.item} • {c.ago}
                    </p>
                  </div>
                  <Badge variant={c.status === 'validado' ? 'success' : 'warning'}>
                    {c.status === 'validado' ? 'Validado' : 'Corrigido'}
                  </Badge>
                </Card>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
