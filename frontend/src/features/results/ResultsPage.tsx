import { Alert, Button, Collapse, Container, Stack } from "@mantine/core";
import { IconAdjustments, IconSearch } from "@tabler/icons-react";
import { useCallback, useEffect, useMemo, useReducer, useState, useSyncExternalStore } from "react";
import { useSearchParams } from "react-router-dom";
import { EmptyState } from "../../components/EmptyState";
import { PageHeader } from "../../components/PageHeader";
import { formatThrownError } from "../../lib/errors";
import { resultsCache } from "../../lib/evaluationCache";
import { discoveredDimensions, loadAllSamples } from "../../lib/loader";
import { LoadingSkeleton } from "./components/LoadingSkeleton";
import { ResultsFilters } from "./components/ResultsFilters";
import { ResultsTabs } from "./components/ResultsTabs";
import { RobustnessSpectrum } from "./components/RobustnessSpectrum";
import { EMPTY_FILTER_VALUES, resultsLoadReducer } from "./resultsLoad";

export function ResultsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [{ rows, err }, dispatchLoad] = useReducer(resultsLoadReducer, {
    rows: resultsCache.peek("all") ?? null,
    err: null,
  });

  const revision = useSyncExternalStore(resultsCache.subscribe, resultsCache.getRevision);

  const loadRows = useCallback(() => {
    let active = true;
    const loadRevision = resultsCache.getRevision();
    const cached = resultsCache.peek("all");
    if (cached) {
      dispatchLoad({ type: "loaded", rows: cached });
      return;
    }
    dispatchLoad({ type: "started" });
    loadAllSamples()
      .then((nextRows) => {
        if (active && resultsCache.getRevision() === loadRevision) {
          dispatchLoad({ type: "loaded", rows: nextRows });
        }
      })
      .catch((e) => {
        if (active && resultsCache.getRevision() === loadRevision) {
          dispatchLoad({ type: "failed", err: formatThrownError(e) });
        }
      });
    return () => { active = false; };
  }, []);

  useEffect(loadRows, [loadRows, revision]);

  const dims = useMemo(() => (rows ? discoveredDimensions(rows) : null), [rows]);
  const [selectedBenchmarks, setSelectedBenchmarks] = useState<string[] | null>(null);
  const [selectedModulations, setSelectedModulations] = useState<string[] | null>(null);
  const [selectedModels, setSelectedModels] = useState<string[] | null>(null);
  const selBm = selectedBenchmarks ?? readSelection(searchParams, "benchmarks", dims?.benchmarks);
  const selMod = selectedModulations ?? readSelection(searchParams, "modulations", dims?.modulations);
  const selModel = selectedModels ?? readSelection(searchParams, "models", dims?.models);
  const requestedView = searchParams.get("view");
  const activeView = RESULT_VIEWS.includes(requestedView ?? "") ? requestedView! : "overview";

  const filtered = useMemo(() => {
    if (!rows) return null;
    return rows.filter(
      (r) =>
        selBm.includes(r.benchmark) &&
        selMod.includes(r.modulation) &&
        selModel.includes(r.model)
    );
  }, [rows, selBm, selMod, selModel]);

  const updateSelection = (
    key: "benchmarks" | "modulations" | "models",
    value: string[],
    all: string[],
    setter: (value: string[]) => void
  ) => {
    setter(value);
    const next = new URLSearchParams(searchParams);
    if (sameSelection(value, all)) next.delete(key);
    else next.set(key, JSON.stringify(value));
    setSearchParams(next, { replace: true });
  };

  const showAllFilters = useCallback(() => {
    if (!dims) return;
    setSelectedBenchmarks(dims.benchmarks);
    setSelectedModulations(dims.modulations);
    setSelectedModels(dims.models);
    const next = new URLSearchParams(searchParams);
    next.delete("benchmarks");
    next.delete("modulations");
    next.delete("models");
    setSearchParams(next, { replace: true });
  }, [dims, searchParams, setSearchParams]);

  const setView = (value: string | null) => {
    if (!value || !RESULT_VIEWS.includes(value)) return;
    const next = new URLSearchParams(searchParams);
    if (value === "overview") next.delete("view");
    else next.set("view", value);
    setSearchParams(next, { replace: true });
  };

  return (
    <Container size="xl" py="lg">
      <Stack gap="lg">
        <PageHeader
          title="Robustness results"
          subtitle="See where model performance changes under systematic modulation."
        />

        {err && <Alert color="red">{err}</Alert>}
        {!rows && !err && <LoadingSkeleton />}

        {rows && dims && filtered && (
          <>
            <RobustnessSpectrum rows={filtered} />

            <Button
              variant="default"
              leftSection={<IconAdjustments size={16} />}
              onClick={() => setFiltersOpen((open) => !open)}
              aria-expanded={filtersOpen}
              w="fit-content"
            >
              {filtersOpen ? "Hide filters" : `Filters · ${selBm.length + selMod.length + selModel.length} active`}
            </Button>
            <Collapse in={filtersOpen}>
              <ResultsFilters
                dims={dims}
                selectedBenchmarks={selBm}
                selectedModulations={selMod}
                selectedModels={selModel}
                onBenchmarksChange={(value) => updateSelection("benchmarks", value, dims.benchmarks, setSelectedBenchmarks)}
                onModulationsChange={(value) => updateSelection("modulations", value, dims.modulations, setSelectedModulations)}
                onModelsChange={(value) => updateSelection("models", value, dims.models, setSelectedModels)}
                onShowAll={showAllFilters}
                onClear={() => {
                  setSelectedBenchmarks([]);
                  setSelectedModulations([]);
                  setSelectedModels([]);
                  const next = new URLSearchParams(searchParams);
                  next.set("benchmarks", "[]");
                  next.set("modulations", "[]");
                  next.set("models", "[]");
                  setSearchParams(next, { replace: true });
                }}
              />
            </Collapse>

            {filtered.length === 0 ? (
              <EmptyState
                icon={IconSearch}
                title="No results"
                body="No samples match the selected benchmarks, modulations, and models."
                color="yellow"
                action={
                  <Button variant="default" size="sm" onClick={showAllFilters}>
                    Clear filters
                  </Button>
                }
              />
            ) : (
              <ResultsTabs
                rows={filtered}
                selBenchmarks={selBm}
                selModulations={selMod}
                value={activeView}
                onChange={setView}
                onRunDeleted={() => resultsCache.invalidate()}
              />
            )}
          </>
        )}
      </Stack>
    </Container>
  );
}

const RESULT_VIEWS = ["overview", "heat", "compare", "perf", "errors", "explore"];

function readSelection(params: URLSearchParams, key: string, all: string[] | undefined) {
  if (!all) return EMPTY_FILTER_VALUES;
  const raw = params.get(key);
  if (!raw) return all;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return all;
    return parsed.filter((value): value is string => typeof value === "string" && all.includes(value));
  } catch {
    return all;
  }
}

function sameSelection(value: string[], all: string[]) {
  return value.length === all.length && all.every((item) => value.includes(item));
}
