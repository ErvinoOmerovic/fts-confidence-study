import { Navigate, useSearchParams } from "react-router-dom";
import { RunPage } from "../features/run/RunPage";

export function Run() {
  const [searchParams] = useSearchParams();
  const legacyTab = searchParams.get("tab");

  if (legacyTab === "modulations") return <Navigate to="/benchmarks" replace />;
  if (legacyTab === "status") return <Navigate to="/status" replace />;
  return <RunPage />;
}
