import { fetchHitl } from "@/lib/api";

export default async function HitlPage() {
  const items = await fetchHitl();
  return (
    <section>
      <h1>HITL queue</h1>
      <p className="lede">Low-confidence approvals and CRITICAL escalations wait here.</p>
      <table className="table" data-testid="hitl-table">
        <thead>
          <tr>
            <th>Review</th>
            <th>Queue</th>
            <th>Status</th>
            <th>Confidence</th>
          </tr>
        </thead>
        <tbody>
          {items.map((i) => (
            <tr key={i.review_id}>
              <td className="mono">{i.review_id}</td>
              <td>
                <span className={`pill ${i.queue === "escalate" ? "bad" : "warn"}`}>{i.queue}</span>
              </td>
              <td>{i.status}</td>
              <td className="mono">{i.overall_confidence.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
