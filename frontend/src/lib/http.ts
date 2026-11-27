import { apiErrorMessage } from "./errors";
import { invalidateEvaluationData } from "./evaluationCache";

export async function getJson<T>(
  url: string,
  fallback: string,
  init?: RequestInit
): Promise<T> {
  const response = await fetch(url, { cache: "no-cache", ...init });
  return parseJsonResponse<T>(response, fallback);
}

export async function postJson<T>(
  url: string,
  body: unknown,
  fallback: string
): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (response.ok) invalidateEvaluationData(url);
  return parseJsonResponse<T>(response, fallback);
}

export async function patchJson<T>(
  url: string,
  body: unknown,
  fallback: string
): Promise<T> {
  const response = await fetch(url, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (response.ok) invalidateEvaluationData(url);
  return parseJsonResponse<T>(response, fallback);
}

export async function deleteJson<T>(url: string, fallback: string): Promise<T> {
  const response = await fetch(url, { method: "DELETE" });
  if (response.ok) invalidateEvaluationData(url);
  return parseJsonResponse<T>(response, fallback);
}

async function parseJsonResponse<T>(response: Response, fallback: string): Promise<T> {
  if (!response.ok) {
    throw new Error(await apiErrorMessage(response, `${fallback} (HTTP ${response.status})`));
  }
  return response.json() as Promise<T>;
}
