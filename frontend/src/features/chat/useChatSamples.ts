import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import { API } from "../../lib/api";
import { formatThrownError } from "../../lib/errors";
import { getJson } from "../../lib/http";
import type { ChatOptions, ChatSample } from "../../lib/types";
import {
  chatFormReducer,
  initialChatFormState,
  type ChatFormAction,
} from "./chatForm";

export function useChatSamples() {
  const [options, setOptions] = useState<ChatOptions | null>(null);
  const [samples, setSamples] = useState<ChatSample[]>([]);
  const [form, dispatchForm] = useReducer(chatFormReducer, initialChatFormState);
  const selectedSampleRef = useRef<ChatSample | null>(null);
  const referenceEditedRef = useRef(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sampleError, setSampleError] = useState<string | null>(null);

  const applySample = useCallback(
    (sample: ChatSample | null) => {
      selectedSampleRef.current = sample;
      referenceEditedRef.current = false;
      dispatchForm({ type: "sampleApplied", sample });
    },
    [dispatchForm]
  );

  const loadOptions = useCallback(() => {
    getJson<ChatOptions>(API.chatOptions, "Chat options could not be loaded")
      .then((data: ChatOptions) => {
        setOptions(data);
        dispatchForm({ type: "optionsLoaded", options: data });
        setLoadError(null);
      })
      .catch((error) => setLoadError(formatThrownError(error)));
  }, []);

  const loadSamples = useCallback(() => {
    if (!form.benchmark || !form.modulation) {
      setSamples([]);
      applySample(null);
      return;
    }
    const params = new URLSearchParams({
      benchmark: form.benchmark,
      modulation: form.modulation,
      seed: String(form.seed),
      limit: String(options?.sample_preview_limit ?? 50),
    });
    getJson<ChatSample[]>(
      `${API.chatSamples}?${params.toString()}`,
      "Samples could not be loaded"
    )
      .then((data: ChatSample[]) => {
        setSamples(data);
        applySample(data[0] ?? null);
        setSampleError(null);
      })
      .catch((error) => {
        setSamples([]);
        applySample(null);
        setSampleError(formatThrownError(error));
      });
  }, [applySample, form.benchmark, form.modulation, form.seed, options?.sample_preview_limit]);

  useEffect(loadOptions, [loadOptions]);
  useEffect(loadSamples, [loadSamples]);

  function dispatchChatForm(action: ChatFormAction) {
    dispatchForm(action);
  }

  function clearSelectedSample() {
    selectedSampleRef.current = null;
  }

  function markReferenceEdited() {
    referenceEditedRef.current = true;
  }

  function selectSample(value: string | null) {
    const next = samples.find((sample) => String(sample.index) === value) ?? null;
    applySample(next);
  }

  return {
    options,
    samples,
    form,
    dispatchForm: dispatchChatForm,
    selectedSampleRef,
    referenceEditedRef,
    loadError,
    sampleError,
    loadOptions,
    selectSample,
    clearSelectedSample,
    markReferenceEdited,
  };
}
