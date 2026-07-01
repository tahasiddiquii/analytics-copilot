export type ChartKind = "table" | "bar" | "line";

export interface QueryResult {
  columns: string[];
  rows: (string | number | null)[][];
  row_count: number;
  truncated: boolean;
}

export interface ChartSpec {
  kind: ChartKind;
  x: string | null;
  y: string | null;
  title: string;
}

export interface Step {
  stage: string;
  detail: string;
}

export interface Answer {
  question: string;
  sql: string | null;
  valid: boolean;
  result: QueryResult | null;
  chart: ChartSpec;
  explanation: string;
  tables_used: string[];
  needs_review: boolean;
  error: string | null;
  trace: { provider: string; model: string; steps: Step[]; attempts: number; cost_usd: number };
}
