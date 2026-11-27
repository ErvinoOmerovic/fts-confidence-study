export const TABLE_PAGE_SIZES = [50, 100, 250] as const;
export const DEFAULT_TABLE_PAGE_SIZE = 100;

export function pageCount(totalItems: number, pageSize: number): number {
  return Math.max(1, Math.ceil(totalItems / pageSize));
}

export function clampPage(page: number, totalItems: number, pageSize: number): number {
  return Math.min(Math.max(1, page), pageCount(totalItems, pageSize));
}

export function paginate<T>(items: T[], page: number, pageSize: number): T[] {
  const safePage = clampPage(page, items.length, pageSize);
  const start = (safePage - 1) * pageSize;
  return items.slice(start, start + pageSize);
}

export function pageRange(
  totalItems: number,
  page: number,
  pageSize: number
): { start: number; end: number } {
  if (totalItems === 0) return { start: 0, end: 0 };
  const safePage = clampPage(page, totalItems, pageSize);
  const start = (safePage - 1) * pageSize + 1;
  return { start, end: Math.min(start + pageSize - 1, totalItems) };
}
