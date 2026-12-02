import { Cpu } from 'lucide-react'
import { Badge } from '../../components/Badge'
import { Card } from '../../components/Card'
import { EstadoCarga } from '../../components/EstadoCarga'
import { PageHeading } from '../../components/PageHeading'
import { apiDispositivos } from '../../lib/api'
import { useCarregar } from '../../lib/useCarregar'

export function DispositivosPage() {
  const { dados: dispositivos, erro, recarregar } = useCarregar(apiDispositivos)

  return (
    <div>
      <PageHeading title="Meus Coletores" subtitle="Equipamentos IoT vinculados à sua cooperativa" />

      {!dispositivos ? (
        <EstadoCarga erro={erro} onTentar={recarregar} />
      ) : dispositivos.length === 0 ? (
        <p className="text-sm text-ink-muted">Nenhum coletor cadastrado na sua cooperativa.</p>
      ) : (
        <ul className="flex flex-col gap-3">
          {dispositivos.map((d) => (
            <li key={d.id}>
              <Card>
                <div className="flex items-center gap-3">
                  <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-surface text-ink-muted">
                    <Cpu size={22} />
                  </span>
                  <div className="flex-1">
                    <p className="font-bold text-ink">{d.name}</p>
                    <p className="text-xs text-ink-muted">Última atividade: {d.lastActivity}</p>
                  </div>
                  <Badge variant={d.active ? 'online' : 'offline'} dot>
                    {d.active ? 'ONLINE' : 'OFFLINE'}
                  </Badge>
                </div>
                <div className="mt-3 flex items-center justify-between border-t border-black/5 pt-3 text-sm">
                  <span className="text-ink-muted">Triagens realizadas hoje:</span>
                  <span className="font-extrabold text-brand">{d.itemsToday} itens</span>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
