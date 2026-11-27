import type { SampleRow } from "../../lib/types";

export const EMPTY_FILTER_VALUES: string[] = [];

export type ResultsLoadState = {
  rows: SampleRow[] | null;
  err: string | null;
};

export type ResultsLoadAction =
  | { type: "started" }
  | { type: "loaded"; rows: SampleRow[] }
  | { type: "failed"; err: string };

export function resultsLoadReducer(
  state: ResultsLoadState,
  action: ResultsLoadAction
): ResultsLoadState {
  switch (action.type) {
    case "started":
      return { rows: null, err: null };
    case "loaded":
      return { rows: action.rows, err: null };
    case "failed":
      return { ...state, err: action.err };
  }
}
