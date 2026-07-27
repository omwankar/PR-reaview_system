import { describe, expect, it } from "vitest";
import { mockEconomics, mockHitl, mockReviews, mockTrace } from "@/lib/api";

describe("dashboard mocks", () => {
  it("has reviews data for the reviews page", () => {
    expect(mockReviews.length).toBeGreaterThan(0);
    expect(mockReviews[0].review_id).toBeTruthy();
  });

  it("has HITL queue items", () => {
    expect(mockHitl[0].queue).toMatch(/approval|escalate/);
  });

  it("has trace events", () => {
    expect(mockTrace.some((e) => e.event_type === "llm.call")).toBe(true);
  });

  it("has economics without secrets", () => {
    const blob = JSON.stringify(mockEconomics);
    expect(blob).not.toMatch(/sk-|SECRET|PRIVATE_KEY|SERVICE_ROLE/i);
    expect(mockEconomics.daily_cap_usd).toBeGreaterThan(0);
  });
});
