"use client";

import { useEffect, useState } from "react";
import type { Answer } from "@/lib/types";
import { ask, getQuestions } from "@/lib/api";
import { Chart } from "@/components/Chart";
import { ResultTable } from "@/components/ResultTable";

export default function Home() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [loading, setLoading] = useState(false);
  const [offline, setOffline] = useState(false);
  const [samples, setSamples] = useState<string[]>([]);

  useEffect(() => {
    getQuestions().then((qs) => setSamples(qs.slice(0, 8)));
  }, []);

  async function run(q: string) {
    setQuestion(q);
    setLoading(true);
    setOffline(false);
    const result = await ask(q);
    if (!result) setOffline(true);
    setAnswer(result);
    setLoading(false);
  }

  return (
    <main className="space-y-6">
      <section>
        <h1 className="text-2xl font-semibold text-white">Ask your data a question</h1>
        <p className="mt-1 text-sm text-slate-400">
          Plain English becomes a read-only SQL query, validated against an allow-list before it ever
          touches the warehouse, executed, charted, and explained. Every step is shown.
        </p>
      </section>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (question.trim()) run(question.trim());
        }}
        className="flex gap-2"
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. top 5 products by revenue"
          className="flex-1 rounded-lg border border-edge bg-panel px-4 py-2.5 text-slate-100 outline-none focus:border-slate-500"
        />
        <button className="rounded-lg bg-sky-700 px-4 py-2.5 font-medium text-white disabled:opacity-50" disabled={loading}>
          {loading ? "…" : "Ask"}
        </button>
      </form>

      <div className="flex flex-wrap gap-2">
        {samples.map((s) => (
          <button key={s} onClick={() => run(s)} className="chip">
            {s}
          </button>
        ))}
      </div>

      {offline && (
        <div className="card text-slate-300">
          Backend offline. Start it with <code className="text-sky-300">analyst serve</code> or{" "}
          <code className="text-sky-300">docker compose up</code>, then ask again.
        </div>
      )}

      {answer && !answer.valid && (
        <div className="card border-amber-900 bg-amber-950/40">
          <p className="text-amber-300">The copilot declined rather than guess.</p>
          <p className="mt-1 text-sm text-slate-400">{answer.error}</p>
          {answer.sql && <pre className="mt-3 overflow-x-auto text-xs text-slate-500">{answer.sql}</pre>}
        </div>
      )}

      {answer && answer.valid && answer.result && (
        <div className="space-y-4">
          <p className="text-slate-200">{answer.explanation}</p>
          <Chart result={answer.result} chart={answer.chart} />
          <ResultTable result={answer.result} />

          <details className="card">
            <summary className="cursor-pointer text-sm font-medium text-white">SQL and graph steps</summary>
            <pre className="mt-3 overflow-x-auto rounded-lg bg-ink p-3 text-xs text-sky-200">{answer.sql}</pre>
            <ul className="mt-3 space-y-1 text-xs text-slate-400">
              {answer.trace.steps.map((s, i) => (
                <li key={i}>
                  <span className="font-mono text-slate-500">{s.stage}</span> · {s.detail}
                </li>
              ))}
            </ul>
            <p className="mt-2 text-xs text-slate-500">
              {answer.trace.provider} · {answer.trace.model} · attempts {answer.trace.attempts} · $
              {answer.trace.cost_usd.toFixed(5)}
            </p>
          </details>
        </div>
      )}
    </main>
  );
}
