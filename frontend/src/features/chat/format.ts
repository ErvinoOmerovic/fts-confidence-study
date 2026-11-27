export function statusColor(status: string) {
  switch (status) {
    case "streaming":
      return "blue";
    case "done":
      return "teal";
    case "error":
      return "red";
    default:
      return "gray";
  }
}

export function formatNumber(value: number | null | undefined) {
  return value === null || value === undefined ? null : value.toLocaleString();
}
