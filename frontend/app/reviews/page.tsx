import { fetchReviews } from "@/lib/api";

export default async function ReviewsPage() {
  const reviews = await fetchReviews();
  return (
    <section>
      <h1>Reviews</h1>
      <p className="lede">Structured findings across security, quality, tests, and docs.</p>
      <table className="table" data-testid="reviews-table">
        <thead>
          <tr>
            <th>Review</th>
            <th>Repo / PR</th>
            <th>Decision</th>
            <th>Confidence</th>
            <th>Findings</th>
          </tr>
        </thead>
        <tbody>
          {reviews.map((r) => (
            <tr key={r.review_id}>
              <td className="mono">{r.review_id}</td>
              <td>
                {r.repo}#{r.pr_number}
              </td>
              <td>
                <span className={`pill ${r.decision === "escalate" ? "bad" : r.decision === "auto_post" ? "ok" : "warn"}`}>
                  {r.decision}
                </span>
              </td>
              <td className="mono">{r.overall_confidence.toFixed(2)}</td>
              <td>{r.findings.length}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
