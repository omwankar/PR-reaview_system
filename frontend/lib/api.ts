export type Finding = {
  agent_type: string;
  severity: string;
  summary: string;
  file_path: string;
  confidence: number;
};

export type Review = {
  review_id: string;
  repo: string;
  pr_number: number;
  decision: string;
  overall_confidence: number;
  findings: Finding[];
  status?: string;
};

export type HitlItem = {
  review_id: string;
  queue: string;
  status: string;
  decision: string;
  overall_confidence: number;
  findings: Finding[];
};

export type TraceEvent = {
  id: string;
  review_id: string;
  event_type: string;
  agent_type: string | null;
  cost_usd: number;
  ts: string;
};

export type Economics = {
  day_spend_usd: number;
  daily_cap_usd: number;
  hitl_pending: number;
  reviews: number;
  llm_mode?: string;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000/api";

async function getJson<T>(path: string, fallback: T): Promise<T> {
  try {
    const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
    if (!res.ok) return fallback;
    return (await res.json()) as T;
  } catch {
    return fallback;
  }
}

export const mockReviews: Review[] = [
  {
    review_id: "rev-demo-1",
    repo: "acme/demo",
    pr_number: 42,
    decision: "approval_queue",
    overall_confidence: 0.62,
    findings: [
      {
        agent_type: "security",
        severity: "HIGH",
        summary: "Unvalidated redirect",
        file_path: "web/redirect.py",
        confidence: 0.62,
      },
    ],
  },
];

export const mockHitl: HitlItem[] = [
  {
    review_id: "rev-demo-1",
    queue: "approval",
    status: "pending",
    decision: "approval_queue",
    overall_confidence: 0.62,
    findings: mockReviews[0].findings,
  },
];

export const mockTrace: TraceEvent[] = [
  {
    id: "e1",
    review_id: "rev-demo-1",
    event_type: "span.start",
    agent_type: "security",
    cost_usd: 0,
    ts: "2026-07-26T10:00:00Z",
  },
  {
    id: "e2",
    review_id: "rev-demo-1",
    event_type: "llm.call",
    agent_type: "security",
    cost_usd: 0.012,
    ts: "2026-07-26T10:00:01Z",
  },
];

export const mockEconomics: Economics = {
  day_spend_usd: 3.42,
  daily_cap_usd: 25,
  hitl_pending: 1,
  reviews: 1,
};

export async function fetchReviews(): Promise<Review[]> {
  const data = await getJson<Review[]>("/reviews", []);
  return data.length ? data : mockReviews;
}

export async function fetchHitl(): Promise<HitlItem[]> {
  const data = await getJson<HitlItem[]>("/hitl/queue", []);
  return data.length ? data : mockHitl;
}

export async function fetchTrace(reviewId: string): Promise<TraceEvent[]> {
  const data = await getJson<TraceEvent[]>(`/trace/${reviewId}`, []);
  return data.length ? data : mockTrace.filter((e) => e.review_id === reviewId || true);
}

export async function fetchEconomics(): Promise<Economics> {
  const data = await getJson<Economics | null>("/economics", null);
  return data ?? mockEconomics;
}
