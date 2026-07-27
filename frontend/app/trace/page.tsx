import { fetchTrace } from "@/lib/api";

export default async function TracePage({
  searchParams,
}: {
  searchParams: { review_id?: string };
}) {
  const reviewId = searchParams.review_id || "rev-demo-1";
  const events = await fetchTrace(reviewId);
  return (
    <section>
      <h1>Trace</h1>
      <p className="lede">
        Immutable <code className="mono">agent_events</code> for review{" "}
        <span className="mono">{reviewId}</span>.
      </p>
      <table className="table" data-testid="trace-table">
        <thead>
          <tr>
            <th>Time</th>
            <th>Type</th>
            <th>Agent</th>
            <th>Cost</th>
          </tr>
        </thead>
        <tbody>
          {events.map((e) => (
            <tr key={e.id}>
              <td className="mono">{e.ts}</td>
              <td>{e.event_type}</td>
              <td>{e.agent_type || "—"}</td>
              <td className="mono">${e.cost_usd.toFixed(4)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
