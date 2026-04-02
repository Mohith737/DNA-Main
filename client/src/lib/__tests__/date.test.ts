import { describe, it, expect } from "vitest";
import {
  startOfWeek,
  addDays,
  toDateInputValue,
} from "../date";

describe("startOfWeek", () => {
  it("returns Monday when given a Wednesday", () => {
    const wed = new Date(2026, 1, 11); // Wed Feb 11 2026
    const result = startOfWeek(wed);
    expect(result.getDay()).toBe(1); // Monday
    expect(toDateInputValue(result)).toBe("2026-02-09");
  });

  it("returns previous Monday when given a Sunday", () => {
    const sun = new Date(2026, 1, 15); // Sun Feb 15 2026
    const result = startOfWeek(sun);
    expect(result.getDay()).toBe(1);
    expect(toDateInputValue(result)).toBe("2026-02-09");
  });
});

describe("addDays", () => {
  it("handles month boundary", () => {
    const base = new Date(2026, 0, 30); // Jan 30
    const result = addDays(base, 3);
    expect(toDateInputValue(result)).toBe("2026-02-02");
  });
});
