/** Rows that a post-hoc judge can still re-evaluate. */
export interface JudgeCandidateRow {
  correct: boolean;
  deterministic_correct?: boolean | null;
  judge_correct?: boolean | null;
  human_correct?: boolean | null;
  judge_evaluation?: string | null;
  judge_used?: boolean;
  judge_error?: string | null;
  error_type: string | null;
}

export function posthocJudgeCandidates<Row extends JudgeCandidateRow>(
  rows: Row[]
): Row[] {
  return rows.filter(
    (row) =>
      (row.deterministic_correct ?? row.correct) === false &&
      row.error_type !== "provider_error" &&
      row.judge_correct == null &&
      row.human_correct == null &&
      row.judge_evaluation == null &&
      (!row.judge_used || row.judge_error != null)
  );
}
