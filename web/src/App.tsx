import { useEffect, useState } from "react"
import type { SubmitEvent } from "react"
import { fill, load, message, predict } from "@/api"
import type { Defaults, Result, Vals } from "@/api"

const START = "savannah"
const FIELDS = [["queue_now", "Ships waiting"], ["arrivals_24h", "Ships arrived today"], ["utilization", "Berths full, %"]] as const
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
const hours = (n: number) => `${Math.round(n)} hour${Math.round(n) === 1 ? "" : "s"}`
const label = "flex flex-col gap-1 text-sm text-mute"
const line = "h-11 w-full min-w-0 rounded-none border-0 border-b border-ink bg-transparent text-base text-ink"

export default function App() {
  const [defaults, setDefaults] = useState<Defaults>()
  const [port, setPort] = useState(START)
  const [vals, setVals] = useState<Vals>({ queue_now: "", arrivals_24h: "", utilization: "" })
  const [result, setResult] = useState<Result>()
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(true)

  useEffect(() => {
    const start = async () => {
      try {
        const s = await load(START)
        setDefaults(s.defaults)
        setVals(s.vals)
        setResult(s.result)
      } catch (err) {
        setError(message(err))
      } finally {
        setBusy(false)
      }
    }
    start()
  }, [])

  const check = async (p: string, v: Vals) => {
    setBusy(true)
    setError("")
    try {
      setResult(await predict(p, v))
    } catch (err) {
      setError(message(err))
    } finally {
      setBusy(false)
    }
  }
  const submit = (e: SubmitEvent<HTMLFormElement>) => {
    e.preventDefault()
    check(port, vals)
  }
  const pick = (p: string) => {
    const v = defaults ? fill(defaults[p]) : vals
    setPort(p)
    setVals(v)
    check(p, v)
  }

  return (
    <main className="min-h-dvh px-6 py-16 sm:px-8">
      <div className="flex max-w-110 flex-col gap-10">
        <form onSubmit={submit} className="flex flex-col gap-7">
          <div className="grid grid-cols-2 gap-x-6 gap-y-5">
            <label className={label}>
              Port
              <select value={port} onChange={(e) => pick(e.target.value)} className={line}>
                {Object.keys(defaults ?? { [START]: 0 }).map((p) => <option key={p} value={p}>{cap(p)}</option>)}
              </select>
            </label>
            {FIELDS.map(([key, name]) => (
              <label key={key} className={label}>
                {name}
                <input type="number" inputMode="decimal" min="0" step="any" value={vals[key]} onChange={(e) => setVals({ ...vals, [key]: e.target.value })} className={line} />
              </label>
            ))}
          </div>
          <button type="submit" disabled={busy} className="h-11 self-start rounded-none border border-ink px-7 text-base hover:bg-ink hover:text-white disabled:border-mute disabled:text-mute">Check</button>
        </form>
        {error ? <p>{error}</p> : result ? (
          <div aria-live="polite" className={busy ? "flex flex-col gap-10 opacity-40" : "flex flex-col gap-10"}>
            <div className="flex flex-col gap-1.5">
              <span className="text-7xl leading-none font-semibold">{Math.round(result.probability * 100)}%</span>
              <span className="text-lg">chance of a long wait</span>
              <span className="text-[15px] text-mute">Confidence: {result.confidence.level}</span>
              <span className="text-[15px] text-mute">Wait: about {hours(result.wait_h.mid)} ({Math.round(result.wait_h.low)} to {Math.round(result.wait_h.high)})</span>
            </div>
            <ul className="flex flex-col gap-1.5 leading-normal">
              {result.factors.map((f) => <li key={f.feature} className={f.effect === "down" ? "text-mute" : ""}>{cap(f.text)}</li>)}
            </ul>
            <p className="leading-normal font-semibold">{result.action}</p>
          </div>
        ) : <p className="text-mute">Checking...</p>}
      </div>
    </main>
  )
}
