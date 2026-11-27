import { describe, expect, it } from "vitest";
import { clampPage, pageCount, pageRange, paginate } from "./pagination";

describe("results pagination", () => {
  it("paginates rows without dropping the last partial page", () => {
    const rows = Array.from({ length: 205 }, (_, index) => index + 1);

    expect(pageCount(rows.length, 100)).toBe(3);
    expect(paginate(rows, 1, 100)).toHaveLength(100);
    expect(paginate(rows, 3, 100)).toEqual([201, 202, 203, 204, 205]);
    expect(pageRange(rows.length, 3, 100)).toEqual({ start: 201, end: 205 });
  });

  it("clamps stale pages after filtering", () => {
    expect(clampPage(8, 25, 100)).toBe(1);
    expect(paginate([1, 2, 3], 8, 100)).toEqual([1, 2, 3]);
  });

  it("uses an empty range when there are no rows", () => {
    expect(pageCount(0, 100)).toBe(1);
    expect(pageRange(0, 1, 100)).toEqual({ start: 0, end: 0 });
  });
});
