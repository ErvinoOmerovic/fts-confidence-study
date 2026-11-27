import { afterEach, describe, expect, it, vi } from "vitest";
import { ResourceCache } from "./resourceCache";

afterEach(() => vi.useRealTimers());

describe("ResourceCache", () => {
  it("expires entries and evicts the least recently used entry", async () => {
    vi.useFakeTimers();
    const cache = new ResourceCache<number, string>(2, 1000);
    await cache.load(1, async () => "one");
    await cache.load(2, async () => "two");
    await cache.load(1, async () => "unused");
    await cache.load(3, async () => "three");
    expect(cache.peek(1)).toBe("one");
    expect(cache.peek(2)).toBeUndefined();
    vi.advanceTimersByTime(1001);
    expect(cache.peek(1)).toBeUndefined();
    expect(await cache.load(1, async () => "fresh")).toBe("fresh");
  });

  it("does not let an invalidated in-flight request overwrite fresh data", async () => {
    const cache = new ResourceCache<number, string>(2, 1000);
    let finish!: (value: string) => void;
    const old = cache.load(1, () => new Promise((resolve) => { finish = resolve; }));
    cache.invalidate(1);
    await cache.load(1, async () => "new");
    finish("old");
    await old;
    expect(cache.peek(1)).toBe("new");
  });

  it("retries failures rather than caching them", async () => {
    const cache = new ResourceCache<number, string>(2, 1000);
    await expect(cache.load(1, async () => { throw new Error("offline"); })).rejects.toThrow("offline");
    expect(await cache.load(1, async () => "recovered")).toBe("recovered");
  });

  it("keeps entries without a TTL until invalidated", async () => {
    vi.useFakeTimers();
    const cache = new ResourceCache<number, string>(2);
    await cache.load(1, async () => "one");
    vi.advanceTimersByTime(24 * 60 * 60 * 1000);
    expect(cache.peek(1)).toBe("one");
    cache.invalidate();
    expect(cache.peek(1)).toBeUndefined();
  });

  it("updates cached values without notifying subscribers", async () => {
    const cache = new ResourceCache<number, string>(2);
    const listener = vi.fn();
    cache.subscribe(listener);
    cache.update(1, () => "ignored");
    expect(cache.peek(1)).toBeUndefined();
    await cache.load(1, async () => "one");
    cache.update(1, (value) => `${value}!`);
    expect(cache.peek(1)).toBe("one!");
    expect(await cache.load(1, async () => "unused")).toBe("one!");
    expect(listener).not.toHaveBeenCalled();
  });
});
