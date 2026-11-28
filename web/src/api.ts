export type Factor = { feature: string; effect: "up" | "down"; text: string }
export type Result = {
  probability: number
  confidence: { score: number; level: string }
  wait_h: { low: number; mid: number; high: number }
  factors: Factor[]
  action: string
}
export type Vals = { queue_now: string; arrivals_24h: string; utilization: string }
type Row = { queue_now: number | null; arrivals_24h: number | null; utilization: number | null }
export type Defaults = Record<string, Row>

async function call<T>(url: string, body?: unknown): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 15000)
  try {
    const res = await fetch(url, { method: body ? "POST" : "GET", headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined, signal: controller.signal })
    if (!res.ok) throw new Error(String(res.status))
    return await res.json()
  } finally {
    clearTimeout(timer)
  }
}

const num = (s: string) => (s === "" ? undefined : Number(s))

export const fill = (r: Row): Vals => ({ queue_now: String(Math.round(r.queue_now ?? 0)), arrivals_24h: String(Math.round(r.arrivals_24h ?? 0)), utilization: String(Math.round((r.utilization ?? 0) * 100)) })

export const predict = (port: string, v: Vals) => call<Result>("/predict", { port, queue_now: num(v.queue_now), arrivals_24h: num(v.arrivals_24h), utilization: v.utilization === "" ? undefined : Number(v.utilization) / 100 })

export const load = async (port: string) => {
  const defaults = await call<Defaults>("/defaults")
  const vals = fill(defaults[port])
  return { defaults, vals, result: await predict(port, vals) }
}

const WORDS: Record<string, string> = { "422": "Please check the numbers.", "503": "No model yet. Run: uv run train" }

export const message = (err: unknown) => WORDS[err instanceof Error ? err.message : ""] ?? "Could not check. Is the API running?"
