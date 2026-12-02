export const brl = (n: number) => n.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })

export const kg = (n: number) =>
  `${n.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} kg`

export const int = (n: number) => n.toLocaleString('pt-BR')

// "76,5%" ou "—" quando ainda não há base para o cálculo
export const percentual = (n: number | null | undefined) =>
  n == null ? '—' : `${n.toFixed(1).replace('.', ',')}%`

export function comparadoComOntem(hoje: number, ontem: number): string {
  if (!ontem) return hoje ? 'Sem registros ontem' : 'Nenhum registro ainda'
  const pct = Math.round(((hoje - ontem) / ontem) * 100)
  return `${pct >= 0 ? '+' : ''}${pct}% que ontem`
}