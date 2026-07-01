import type { ChartSpec, QueryResult } from "@/lib/types";

function toNumber(v: string | number | null): number {
  return typeof v === "number" ? v : Number(v ?? 0);
}

export function Chart({ result, chart }: { result: QueryResult; chart: ChartSpec }) {
  if (chart.kind === "table" || result.columns.length !== 2) return null;

  const labels = result.rows.map((r) => String(r[0]));
  const values = result.rows.map((r) => toNumber(r[1]));
  const max = Math.max(...values, 1);
  const W = 720;
  const H = 240;
  const pad = 28;
  const innerW = W - pad * 2;
  const innerH = H - pad * 2;
  const stepX = innerW / Math.max(labels.length - (chart.kind === "line" ? 1 : 0), 1);

  return (
    <div className="card overflow-x-auto">
      <p className="mb-2 text-sm font-medium text-white">{chart.title}</p>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={chart.title}>
        <line x1={pad} y1={H - pad} x2={W - pad} y2={H - pad} stroke="#1f2937" />
        {chart.kind === "bar" &&
          values.map((v, i) => {
            const h = (v / max) * innerH;
            const bw = Math.max(stepX * 0.6, 2);
            const x = pad + i * stepX + (stepX - bw) / 2;
            return <rect key={i} x={x} y={H - pad - h} width={bw} height={h} fill="#38bdf8" rx={2} />;
          })}
        {chart.kind === "line" && (
          <polyline
            fill="none"
            stroke="#38bdf8"
            strokeWidth={2}
            points={values.map((v, i) => `${pad + i * stepX},${H - pad - (v / max) * innerH}`).join(" ")}
          />
        )}
      </svg>
      <div className="mt-1 flex justify-between text-xs text-slate-500">
        <span>{labels[0]}</span>
        <span>{labels[labels.length - 1]}</span>
      </div>
    </div>
  );
}
