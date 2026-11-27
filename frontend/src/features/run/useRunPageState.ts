import { useEffect, useRef } from "react";
import { useEvaluationRunState } from "./useEvaluationRunState";
import { useModulationCreationState } from "./useModulationCreationState";
import { useRunOptions } from "./useRunOptions";

export function useRunPageState() {
  const initializedRef = useRef(false);
  const { options, setOptions, loadErr } = useRunOptions();
  const evaluation = useEvaluationRunState(options);
  const modulations = useModulationCreationState({
    options,
    setOptions,
    onCreatedModulation: evaluation.selectCreatedModulation,
  });

  useEffect(() => {
    if (!options || initializedRef.current) return;
    initializedRef.current = true;
    evaluation.initializeFromOptions(options);
    modulations.initializeFromOptions(options);
  }, [evaluation, modulations, options]);

  return {
    ...evaluation,
    ...modulations,
    loadErr,
    options,
  };
}
