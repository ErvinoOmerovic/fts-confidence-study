import { ActionIcon, Indicator, Tooltip } from "@mantine/core";
import { IconActivity } from "@tabler/icons-react";
import { Link } from "react-router-dom";
import type { RunState } from "../../../lib/types";
import { useRunStatus } from "./RunStatusContext";

const STATUS_APPEARANCE: Record<RunState, { color: string; label: string }> = {
  idle: { color: "teal", label: "No evaluation is running" },
  queued: { color: "yellow", label: "Evaluation queued" },
  running: { color: "yellow", label: "Evaluation running" },
  done: { color: "teal", label: "Last evaluation completed" },
  error: { color: "red", label: "Evaluation failed" },
};

export function RunStatusIndicator() {
  const { status, error } = useRunStatus();
  const appearance = error
    ? { color: "red", label: "Run status is unavailable" }
    : STATUS_APPEARANCE[status?.state ?? "idle"];
  const active = status?.state === "running" || status?.state === "queued";
  const runningCount = status?.active ? 1 : 0;
  const queuedCount = status?.queued.length ?? 0;
  const counts = active
    ? ` · ${runningCount} running · ${queuedCount} queued`
    : "";

  return (
    <>
      <span className="prism-sr-only" aria-live="polite">
        {`${appearance.label}${counts}`}
      </span>
      <Tooltip label={`${appearance.label}${counts} · View status`}>
        <Indicator color={appearance.color} size={9} offset={4} processing={active}>
          <ActionIcon
            component={Link}
            to="/status"
            variant="default"
            size="lg"
            aria-label={`${appearance.label}${counts}. View run status`}
          >
            <IconActivity size={18} />
          </ActionIcon>
        </Indicator>
      </Tooltip>
    </>
  );
}
