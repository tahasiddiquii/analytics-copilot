import type { QueryResult } from "@/lib/types";

export function ResultTable({ result }: { result: QueryResult }) {
  return (
    <div className="card overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-edge text-slate-400">
            {result.columns.map((c) => (
              <th key={c} className="px-3 py-2 font-medium">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {result.rows.slice(0, 20).map((row, i) => (
            <tr key={i} className="border-b border-edge/50">
              {row.map((v, j) => (
                <td key={j} className="px-3 py-1.5 text-slate-200">
                  {v === null ? "—" : String(v)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-xs text-slate-500">
        {result.row_count} row{result.row_count !== 1 ? "s" : ""}
        {result.truncated ? " (capped)" : ""}
      </p>
    </div>
  );
}
