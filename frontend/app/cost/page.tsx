import { fetchEconomics } from "@/lib/api";

export default async function CostPage() {
  const eco = await fetchEconomics();
  const pct = Math.min(100, (eco.day_spend_usd / eco.daily_cap_usd) * 100);
  return (
    <section>
      <h1>Cost</h1>
      <p className="lede">BudgetGuard reads day spend before every LLM call.</p>
      <div className="panel" data-testid="cost-panel">
        <div className="stat">${eco.day_spend_usd.toFixed(2)}</div>
        <p className="lede" style={{ marginBottom: 0 }}>
          of ${eco.daily_cap_usd.toFixed(2)} daily cap ({pct.toFixed(0)}%)
        </p>
      </div>
      <div className="panel">
        <p>
          Reviews: <span className="mono">{eco.reviews}</span>
        </p>
        <p>
          HITL pending: <span className="mono">{eco.hitl_pending}</span>
        </p>
        {eco.llm_mode ? (
          <p>
            LLM mode: <span className="mono">{eco.llm_mode}</span>
          </p>
        ) : null}
      </div>
    </section>
  );
}
