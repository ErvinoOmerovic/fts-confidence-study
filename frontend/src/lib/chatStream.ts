import { useCallback, useRef, useState } from "react";
import { API } from "./api";
import { apiErrorMessage, formatApiDetail, formatThrownError } from "./errors";
import type {
  ChatEvaluation,
  ChatRunRequest,
  ChatSideOutput,
} from "./types";

type SideStatus = "idle" | "streaming" | "done" | "error";

export interface ChatSideState {
  status: SideStatus;
  text: string;
  reasoning: string;
  output: ChatSideOutput | null;
  error: string | null;
}

interface ChatStreamState {
  left: ChatSideState;
  right: ChatSideState;
  evaluation: ChatEvaluation | null;
  running: boolean;
  error: string | null;
}

const emptySide: ChatSideState = {
  status: "idle",
  text: "",
  reasoning: "",
  output: null,
  error: null,
};

const initialState: ChatStreamState = {
  left: emptySide,
  right: emptySide,
  evaluation: null,
  running: false,
  error: null,
};

export function useChatStream() {
  const [state, setState] = useState<ChatStreamState>(initialState);
  const abortRef = useRef<AbortController | null>(null);

  const stop = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setState((current) => ({ ...current, running: false }));
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setState(initialState);
  }, []);

  const start = useCallback(async (request: ChatRunRequest) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setState({
      left: { ...emptySide, status: "streaming" },
      right: { ...emptySide, status: "streaming" },
      evaluation: null,
      running: true,
      error: null,
    });

    try {
      const response = await fetch(API.chatStream, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(request),
        signal: controller.signal,
      });
      if (!response.ok) {
        throw new Error(
          await apiErrorMessage(
            response,
            `Chat stream failed (HTTP ${response.status})`
          )
        );
      }
      if (!response.body) throw new Error("Chat stream returned no response body.");

      const decoder = new TextDecoder();
      let buffer = "";

      for await (const value of response.body as unknown as AsyncIterable<Uint8Array>) {
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.trim()) continue;
          applyEvent(JSON.parse(line));
        }
      }
      if (buffer.trim()) applyEvent(JSON.parse(buffer));
    } catch (error) {
      if ((error as Error).name === "AbortError") return;
      setState((current) => ({
        ...current,
        running: false,
        error: formatThrownError(error),
        left: current.left.status === "streaming" ? { ...current.left, status: "error" } : current.left,
        right: current.right.status === "streaming" ? { ...current.right, status: "error" } : current.right,
      }));
    } finally {
      abortRef.current = null;
      setState((current) => ({ ...current, running: false }));
    }
  }, []);

  function applyEvent(event: Record<string, unknown>) {
    setState((current) => reduceEvent(current, event));
  }

  return { state, start, stop, reset };
}

function reduceEvent(
  state: ChatStreamState,
  event: Record<string, unknown>
): ChatStreamState {
  switch (event.event) {
    case "left_delta":
      return appendDelta(state, "left", String(event.delta ?? ""));
    case "right_delta":
      return appendDelta(state, "right", String(event.delta ?? ""));
    case "left_thinking_delta":
      return appendReasoning(state, "left", String(event.delta ?? ""));
    case "right_thinking_delta":
      return appendReasoning(state, "right", String(event.delta ?? ""));
    case "left_done":
      return finishSide(state, "left", event.output as ChatSideOutput | undefined);
    case "right_done":
      return finishSide(state, "right", event.output as ChatSideOutput | undefined);
    case "error": {
      const side = event.side === "right" ? "right" : "left";
      return {
        ...state,
        [side]: {
          ...state[side],
          status: "error",
          error: formatApiDetail(event.message, "Provider error"),
          output: (event.output as ChatSideOutput | undefined) ?? state[side].output,
        },
      };
    }
    case "evaluation":
      return { ...state, evaluation: event as unknown as ChatEvaluation };
    case "done":
      return { ...state, running: false };
    default:
      return state;
  }
}

function appendDelta(
  state: ChatStreamState,
  side: "left" | "right",
  delta: string
): ChatStreamState {
  return {
    ...state,
    [side]: {
      ...state[side],
      status: "streaming",
      text: state[side].text + delta,
    },
  };
}

function appendReasoning(
  state: ChatStreamState,
  side: "left" | "right",
  delta: string
): ChatStreamState {
  return {
    ...state,
    [side]: {
      ...state[side],
      status: "streaming",
      reasoning: state[side].reasoning + delta,
    },
  };
}

function finishSide(
  state: ChatStreamState,
  side: "left" | "right",
  output?: ChatSideOutput
): ChatStreamState {
  return {
    ...state,
    [side]: {
      ...state[side],
      status: output?.error_type ? "error" : "done",
      text: output?.text ?? state[side].text,
      reasoning: output?.thinking ?? state[side].reasoning,
      output: output ?? state[side].output,
      error: output?.error_message ?? state[side].error,
    },
  };
}
