/**
 * Bounded memory cache with shared requests and mutation-safe writes.
 * Entries live until evicted or invalidated unless a TTL is given.
 */
export class ResourceCache<K, V> {
  private values = new Map<K, { value: V; expires: number }>();
  private pending = new Map<K, Promise<V>>();
  private listeners = new Set<() => void>();
  private revision = 0;

  constructor(private capacity: number, private ttlMs = Infinity) {}

  peek(key: K): V | undefined {
    const entry = this.values.get(key);
    if (!entry || entry.expires <= Date.now()) return undefined;
    return entry.value;
  }

  load(key: K, fetcher: () => Promise<V>): Promise<V> {
    const cached = this.peek(key);
    if (cached !== undefined) {
      const entry = this.values.get(key)!;
      this.values.delete(key);
      this.values.set(key, entry);
      return Promise.resolve(cached);
    }
    const pending = this.pending.get(key);
    if (pending) return pending;
    const request = fetcher().then((value) => {
      // Invalidated requests must not repopulate the cache or replace newer data.
      if (this.pending.get(key) === request) {
        this.values.delete(key);
        this.values.set(key, { value, expires: Date.now() + this.ttlMs });
        while (this.values.size > this.capacity) {
          this.values.delete(this.values.keys().next().value!);
        }
      }
      return value;
    }).finally(() => {
      if (this.pending.get(key) === request) this.pending.delete(key);
    });
    this.pending.set(key, request);
    return request;
  }

  /**
   * Replace a cached value after a local mutation the caller has already applied
   * to its own state. Does nothing when the entry is absent and does not notify
   * subscribers, so views holding the value do not reload.
   */
  update(key: K, updater: (value: V) => V) {
    const entry = this.values.get(key);
    if (!entry || entry.expires <= Date.now()) return;
    entry.value = updater(entry.value);
  }

  invalidate(key?: K) {
    if (key === undefined) {
      this.values.clear();
      this.pending.clear();
    } else {
      this.values.delete(key);
      this.pending.delete(key);
    }
    this.revision += 1;
    this.listeners.forEach((listener) => listener());
  }

  getRevision = () => this.revision;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };
}
