interface ValidationDetail {
  loc?: unknown;
  msg?: unknown;
  type?: unknown;
}

interface ApiErrorBody {
  detail?: unknown;
}

export function formatThrownError(error: unknown): string {
  if (error instanceof Error) return error.message;
  return formatApiDetail(error, "Unexpected error");
}

export function isAbortError(error: unknown): boolean {
  return error instanceof Error && error.name === "AbortError";
}

export async function apiErrorMessage(
  response: Response,
  fallback: string
): Promise<string> {
  const body = (await response.json().catch(() => null)) as ApiErrorBody | null;
  return formatApiDetail(body?.detail, fallback);
}

export function formatApiDetail(detail: unknown, fallback: string): string {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map(formatValidationDetail)
      .filter((message): message is string => Boolean(message));
    if (messages.length > 0) return messages.join("; ");
  }
  if (isRecord(detail)) {
    if (typeof detail.message === "string" && detail.message.trim()) {
      return detail.message;
    }
    if (typeof detail.msg === "string" && detail.msg.trim()) {
      return detail.msg;
    }
    return JSON.stringify(detail);
  }
  return fallback;
}

function formatValidationDetail(detail: unknown): string | null {
  if (typeof detail === "string") return detail;
  if (!isRecord(detail)) return null;

  const validation = detail as ValidationDetail;
  const message = typeof validation.msg === "string" ? validation.msg : null;
  if (!message) return JSON.stringify(detail);

  const location = formatLocation(validation.loc);
  return location ? `${location}: ${message}` : message;
}

function formatLocation(location: unknown): string | null {
  if (!Array.isArray(location)) return null;
  const parts: string[] = [];
  for (const part of location) {
    const value = String(part);
    if (value && value !== "body" && value !== "query" && value !== "path") {
      parts.push(value);
    }
  }
  return parts.length > 0 ? parts.join(".") : null;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}
