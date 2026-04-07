import { useMemo, useState } from 'react'

type ShockType =
  | 'attrition'
  | 'bureaucratic_spike'
  | 'prestige_loss'
  | 'budget_cut'
  | 'targeted_role_loss'
  | 'reform'

type MetricKey =
  | 'share_active_collectives'
  | 'mean_members'
  | 'mean_functional_output'
  | 'mean_burnout'

type MetricPoint = {
  tick: number
  share_active_collectives: number
  mean_members: number
  mean_functional_output: number
  mean_integral_reproduction_capacity: number
  mean_burnout: number
  mean_newcomer_share: number
}

const defaultScenario = {
  ticks: 60,
  n_collectives: 50,
  seed: 42,
  roles: { brokers: 4, translators: 8, teachers: 28 },
  capitals_init: {
    cultural_mean: 0.62,
    symbolic_mean: 0.38,
    institutional_mean: 0.31,
    energy_mean: 0.7,
    burnout_mean: 0.1,
    orientation_mean: 0.35,
    std: 0.12,
  },
  collective_orientation: 0.35,
  initial_pedagogical_stock: 0.55,
  initial_budget_resource: 0.55,
  initial_legitimacy: 0.5,
  initial_workload_pressure: 0.45,
  minor_frictions: {
    probability: 0.15,
    paperwork_increase: 0.04,
    conflict_probability: 0.05,
    max_monthly_exit: 1,
  },
  major_shock: {
    tick: 24,
    type: 'attrition' as ShockType,
    target: 'all',
    share: 0.2,
  },
  recruitment: {
    broker_base: 0.12,
    translator_base: 0.25,
    teacher_base: 0.55,
    grace_period: 3,
  },
  environment: {
    labor_market_quality: 0.52,
    profession_status: 0.43,
    policy_pressure: 0.61,
    salary_regime: 0.45,
    reform_intensity: 0.25,
  },
  thresholds: {
    phi_min: 0.1,
    output_min: 0.1,
    burnout_max: 0.9,
  },
}

type RunResponse = {
  runs: number
  scenario: typeof defaultScenario
  metrics?: MetricPoint[]
  results: MetricPoint[][]
  summaries: Array<Record<string, unknown>>
}

function clamp01(value: number) {
  return Math.max(0, Math.min(1, value))
}

function percent(n: number) {
  return `${Math.round(n * 100)}%`
}

export default function App() {
  const [scenario, setScenario] = useState(defaultScenario)
  const [runs, setRuns] = useState(1)
  const [loading, setLoading] = useState(false)
  const [response, setResponse] = useState<RunResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const update = (path: string[], value: number | string) => {
    setScenario((prev) => {
      const copy: any = structuredClone(prev)
      let ref: any = copy
      for (let i = 0; i < path.length - 1; i++) ref = ref[path[i]]
      ref[path[path.length - 1]] = value
      return copy
    })
  }

  const fragility = useMemo(() => {
    const raw =
      scenario.environment.policy_pressure * 0.3 +
      scenario.initial_workload_pressure * 0.3 +
      scenario.capitals_init.burnout_mean * 0.2 +
      scenario.major_shock.share * 0.2 -
      scenario.environment.profession_status * 0.15
    return clamp01(raw)
  }, [scenario])

  const metrics = useMemo(() => {
    if (response?.metrics?.length) return response.metrics
    if (response?.results?.length) return response.results[0]
    return []
  }, [response])

  const latestMetrics = useMemo(() => {
    if (!metrics.length) return null
    return metrics[metrics.length - 1]
  }, [metrics])

  const dashboardCharts: Array<{
    key: MetricKey
    title: string
    color: string
    format: (value: number) => string
    domain?: [number, number]
  }> = [
    {
      key: 'share_active_collectives',
      title: 'share_active_collectives',
      color: '#2563eb',
      format: percent,
      domain: [0, 1],
    },
    {
      key: 'mean_members',
      title: 'mean_members',
      color: '#0f766e',
      format: (value) => value.toFixed(2),
    },
    {
      key: 'mean_functional_output',
      title: 'mean_functional_output',
      color: '#ea580c',
      format: (value) => value.toFixed(3),
      domain: [0, 1],
    },
    {
      key: 'mean_burnout',
      title: 'mean_burnout',
      color: '#dc2626',
      format: (value) => value.toFixed(3),
      domain: [0, 1],
    },
  ]

  async function handleRun() {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('http://localhost:8000/runs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scenario, runs }),
      })
      if (!res.ok) {
        const text = await res.text()
        throw new Error(text || 'Run failed')
      }
      const data: RunResponse = await res.json()
      setResponse(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unknown error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <div className="hero">
        <div>
          <div className="eyebrow">EduFieldSim · VSCode starter</div>
          <h1>Scenario Builder + API runner</h1>
          <p>
            Минимальная связка фронтенда и backend API для запуска симуляции и просмотра итоговых метрик.
          </p>
        </div>
        <div className="hero-actions">
          <button className="btn btn-secondary" onClick={() => setScenario(defaultScenario)}>Сбросить</button>
          <button className="btn" onClick={handleRun} disabled={loading}>
            {loading ? 'Запуск...' : 'Запустить'}
          </button>
        </div>
      </div>

      <div className="grid grid-4">
        <div className="card stat"><div className="label">Агентов в коллективе</div><div className="value">{scenario.roles.brokers + scenario.roles.translators + scenario.roles.teachers}</div></div>
        <div className="card stat"><div className="label">Ориентация поля</div><div className="value">{percent(scenario.collective_orientation)}</div></div>
        <div className="card stat"><div className="label">Крупный шок</div><div className="value">{scenario.major_shock.type}</div></div>
        <div className="card stat"><div className="label">Хрупкость</div><div className="value">{percent(fragility)}</div></div>
      </div>

      <div className="layout">
        <div className="stack">
          <div className="card">
            <h2>Общее</h2>
            <div className="grid grid-3">
              <Field label="Ticks"><input type="number" value={scenario.ticks} onChange={(e) => update(['ticks'], Number(e.target.value))} /></Field>
              <Field label="Коллективов"><input type="number" value={scenario.n_collectives} onChange={(e) => update(['n_collectives'], Number(e.target.value))} /></Field>
              <Field label="Runs"><input type="number" value={runs} onChange={(e) => setRuns(Number(e.target.value))} /></Field>
              <Field label="Брокеры"><input type="number" value={scenario.roles.brokers} onChange={(e) => update(['roles', 'brokers'], Number(e.target.value))} /></Field>
              <Field label="Трансляторы"><input type="number" value={scenario.roles.translators} onChange={(e) => update(['roles', 'translators'], Number(e.target.value))} /></Field>
              <Field label="Преподаватели"><input type="number" value={scenario.roles.teachers} onChange={(e) => update(['roles', 'teachers'], Number(e.target.value))} /></Field>
            </div>
          </div>

          <div className="card">
            <h2>Капиталы и коллектив</h2>
            <div className="grid grid-2">
              <RangeField label="Культурный капитал" value={scenario.capitals_init.cultural_mean} onChange={(v) => update(['capitals_init', 'cultural_mean'], v)} />
              <RangeField label="Символический капитал" value={scenario.capitals_init.symbolic_mean} onChange={(v) => update(['capitals_init', 'symbolic_mean'], v)} />
              <RangeField label="Институциональный капитал" value={scenario.capitals_init.institutional_mean} onChange={(v) => update(['capitals_init', 'institutional_mean'], v)} />
              <RangeField label="Энергия" value={scenario.capitals_init.energy_mean} onChange={(v) => update(['capitals_init', 'energy_mean'], v)} />
              <RangeField label="Выгорание" value={scenario.capitals_init.burnout_mean} onChange={(v) => update(['capitals_init', 'burnout_mean'], v)} />
              <RangeField label="Ориентация коллектива" value={scenario.collective_orientation} onChange={(v) => update(['collective_orientation'], v)} />
              <RangeField label="Запас практик" value={scenario.initial_pedagogical_stock} onChange={(v) => update(['initial_pedagogical_stock'], v)} />
              <RangeField label="Оргресурс" value={scenario.initial_budget_resource} onChange={(v) => update(['initial_budget_resource'], v)} />
              <RangeField label="Легитимность" value={scenario.initial_legitimacy} onChange={(v) => update(['initial_legitimacy'], v)} />
              <RangeField label="Нагрузка" value={scenario.initial_workload_pressure} onChange={(v) => update(['initial_workload_pressure'], v)} />
            </div>
          </div>

          <div className="card">
            <h2>Шоки и среда</h2>
            <div className="grid grid-2">
              <Field label="Tick шока"><input type="number" value={scenario.major_shock.tick} onChange={(e) => update(['major_shock', 'tick'], Number(e.target.value))} /></Field>
              <Field label="Тип шока">
                <select value={scenario.major_shock.type} onChange={(e) => update(['major_shock', 'type'], e.target.value)}>
                  <option value="attrition">attrition</option>
                  <option value="bureaucratic_spike">bureaucratic_spike</option>
                  <option value="prestige_loss">prestige_loss</option>
                  <option value="budget_cut">budget_cut</option>
                  <option value="targeted_role_loss">targeted_role_loss</option>
                  <option value="reform">reform</option>
                </select>
              </Field>
              <Field label="Target"><input value={scenario.major_shock.target} onChange={(e) => update(['major_shock', 'target'], e.target.value)} /></Field>
              <RangeField label="Интенсивность шока" value={scenario.major_shock.share} onChange={(v) => update(['major_shock', 'share'], v)} />
              <RangeField label="Качество рынка труда" value={scenario.environment.labor_market_quality} onChange={(v) => update(['environment', 'labor_market_quality'], v)} />
              <RangeField label="Статус профессии" value={scenario.environment.profession_status} onChange={(v) => update(['environment', 'profession_status'], v)} />
              <RangeField label="Давление политики" value={scenario.environment.policy_pressure} onChange={(v) => update(['environment', 'policy_pressure'], v)} />
              <RangeField label="Зарплатный режим" value={scenario.environment.salary_regime} onChange={(v) => update(['environment', 'salary_regime'], v)} />
            </div>
          </div>
        </div>

        <div className="stack">
          <div className="card">
            <div className="section-head">
              <h2>Results Dashboard</h2>
              {response ? <span className="muted">runs averaged: {response.runs}</span> : null}
            </div>
            {!metrics.length ? (
              <p className="muted">No metrics yet. Run a scenario to see time series.</p>
            ) : (
              <div className="chart-grid">
                {dashboardCharts.map((chart) => (
                  <MetricChart
                    key={chart.key}
                    title={chart.title}
                    color={chart.color}
                    values={metrics.map((point) => point[chart.key])}
                    format={chart.format}
                    domain={chart.domain}
                  />
                ))}
              </div>
            )}
          </div>

          <div className="card">
            <h2>Payload preview</h2>
            <pre>{JSON.stringify(scenario, null, 2)}</pre>
          </div>

          <div className="card">
            <h2>Результат</h2>
            {error ? <div className="error">{error}</div> : null}
            {!latestMetrics ? (
              <p className="muted">Пока нет данных. Запусти сценарий.</p>
            ) : (
              <div className="result-grid">
                <ResultLine label="Активные коллективы" value={percent(latestMetrics.share_active_collectives)} />
                <ResultLine label="Среднее число участников" value={latestMetrics.mean_members.toFixed(2)} />
                <ResultLine label="Функциональный выход" value={latestMetrics.mean_functional_output.toFixed(3)} />
                <ResultLine label="Воспроизводственная ёмкость" value={latestMetrics.mean_integral_reproduction_capacity.toFixed(3)} />
                <ResultLine label="Среднее выгорание" value={latestMetrics.mean_burnout.toFixed(3)} />
                <ResultLine label="Доля новичков" value={latestMetrics.mean_newcomer_share.toFixed(3)} />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  )
}

function RangeField({ label, value, onChange }: { label: string; value: number; onChange: (v: number) => void }) {
  return (
    <label className="field">
      <span>{label} <strong>{percent(value)}</strong></span>
      <input type="range" min="0" max="1" step="0.01" value={value} onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  )
}

function ResultLine({ label, value }: { label: string; value: string }) {
  return (
    <div className="result-line">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}

function MetricChart({
  title,
  values,
  color,
  format,
  domain,
}: {
  title: string
  values: number[]
  color: string
  format: (value: number) => string
  domain?: [number, number]
}) {
  const latestValue = values[values.length - 1] ?? 0

  return (
    <div className="chart-card">
      <div className="chart-header">
        <span>{title}</span>
        <strong>{format(latestValue)}</strong>
      </div>
      <MiniLineChart values={values} color={color} domain={domain} />
    </div>
  )
}

function MiniLineChart({
  values,
  color,
  domain,
}: {
  values: number[]
  color: string
  domain?: [number, number]
}) {
  const width = 320
  const height = 160
  const padding = 16

  if (!values.length) {
    return <div className="chart-empty">No data</div>
  }

  const min = domain?.[0] ?? Math.min(...values)
  const max = domain?.[1] ?? Math.max(...values)
  const span = max - min || 1
  const chartWidth = width - padding * 2
  const chartHeight = height - padding * 2

  const points = values
    .map((value, index) => {
      const x = padding + (chartWidth * index) / Math.max(values.length - 1, 1)
      const y = height - padding - ((value - min) / span) * chartHeight
      return `${x},${y}`
    })
    .join(' ')

  return (
    <svg className="chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Metric chart">
      <line x1={padding} y1={padding} x2={width - padding} y2={padding} className="chart-grid-line" />
      <line x1={padding} y1={height / 2} x2={width - padding} y2={height / 2} className="chart-grid-line" />
      <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} className="chart-grid-line" />
      <polyline fill="none" stroke={color} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" points={points} />
    </svg>
  )
}
