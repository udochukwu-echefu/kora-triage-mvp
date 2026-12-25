import { expect, it } from "vitest";
import { eventScope } from "./DecisionAuditView";
import { EMPTY_FILTERS, filterTickets } from "./QueuePane";

it("keeps worker events and unrecognized actions out of human audit results", () => {
  expect(eventScope({ event_type: "delivery_retry_scheduled" })).toBe("automation");
  expect(eventScope({ event_type: "delivery_uncertain" })).toBe("automation");
  expect(eventScope({ event_type: "delivery_failed" })).toBe("automation");
  expect(eventScope({ event_type: "human_approved" })).toBe("human");
  expect(eventScope({ event_type: "policy_paused" })).toBe("governance");
  expect(eventScope({ event_type: "new_event" })).toBe("other");
});

it("limits review and ownership drill-downs to open cases without hiding resolved cases from search", () => {
  const ticket = { customer: { name: "Ada" }, source: "groq", lifecycle: { state: "triaged" } };
  const resolved = { ...ticket, lifecycle: { state: "resolved" } };
  const assigned = { ...ticket, assignee: "Sam" };
  const queue = [ticket, resolved, assigned, { ...resolved, assignee: "Sam" }];
  const matches = (filters) => filterTickets(queue, "Ada", { ...EMPTY_FILTERS, ...filters });
  expect(matches({})).toEqual(queue);
  expect(matches({ review: true })).toEqual([ticket, assigned]);
  expect(matches({ unassigned: true })).toEqual([ticket]);
  expect(matches({ assignee: "Sam" })).toEqual([assigned]);
});
