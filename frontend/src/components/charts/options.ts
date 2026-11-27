import type { ComboSummary, PivotMatrix } from "../../lib/metrics";

const PRISM_COLORS = [
  "#63D3E3",
  "#8D7BF6",
  "#FF6B70",
  "#89A7B8",
  "#C7A8FF",
  "#36A8B8",
];

const VIRIDIS = [
  "#101A28",
  "#183344",
  "#205064",
  "#2D7182",
  "#43A7B6",
  "#72E0E8",
];

const DIVERGING = [
  "#A93043",
  "#D14E5E",
  "#E99198",
  "#344252",
  "#80C6D0",
  "#4BA6B7",
  "#1E7D91",
];

const AXIS_LABEL = {
  fontFamily: "'Fragment Mono', ui-monospace, monospace",
  fontSize: 11,
};

const CELL_LABEL = {
  fontFamily: "'Fragment Mono', ui-monospace, monospace",
  fontSize: 11,
  fontWeight: 600,
  color: "#fff",
  textBorderColor: "rgba(0,0,0,0.55)",
  textBorderWidth: 2,
};

type HeatmapPoint = { data: [number, number, number] };
type BarLabelPoint = { value: number };
type ScatterPoint = {
  seriesName: string;
  data: [number, number, number, string];
};

export function heatmapAccuracyOption(pivot: PivotMatrix) {
  const data: [number, number, number][] = [];
  for (let mi = 0; mi < pivot.models.length; mi++) {
    for (let ki = 0; ki < pivot.modulations.length; ki++) {
      const v = pivot.values[mi][ki];
      if (v != null) data.push([ki, mi, v]);
    }
  }
  return {
    tooltip: {
      position: "top",
      formatter: (p: HeatmapPoint) =>
        `${pivot.models[p.data[1]]} · ${pivot.modulations[p.data[0]]}<br/><b>${(p.data[2] * 100).toFixed(1)}%</b>`,
    },
    grid: { left: 110, right: 30, top: 20, bottom: 50 },
    xAxis: {
      type: "category",
      data: pivot.modulations,
      splitArea: { show: true },
      axisLabel: AXIS_LABEL,
    },
    yAxis: {
      type: "category",
      data: pivot.models,
      splitArea: { show: true },
      axisLabel: AXIS_LABEL,
    },
    visualMap: {
      min: 0,
      max: 1,
      calculable: true,
      orient: "horizontal",
      left: "center",
      bottom: 0,
      inRange: { color: VIRIDIS },
      formatter: (v: number) => `${(v * 100).toFixed(0)}%`,
    },
    series: [
      {
        type: "heatmap",
        data,
        label: {
          show: true,
          formatter: (p: HeatmapPoint) => `${(p.data[2] * 100).toFixed(1)}%`,
          ...CELL_LABEL,
        },
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowColor: "rgba(0,0,0,0.4)",
          },
        },
      },
    ],
  };
}

export function heatmapDeltaOption(delta: PivotMatrix, baseline: string) {
  const data: [number, number, number][] = [];
  let maxAbs = 0.01;
  for (let mi = 0; mi < delta.models.length; mi++) {
    for (let ki = 0; ki < delta.modulations.length; ki++) {
      const v = delta.values[mi][ki];
      if (v != null) {
        data.push([ki, mi, v]);
        maxAbs = Math.max(maxAbs, Math.abs(v));
      }
    }
  }
  return {
    tooltip: {
      position: "top",
      formatter: (p: HeatmapPoint) =>
        `${delta.models[p.data[1]]} · ${delta.modulations[p.data[0]]}<br/>Δ vs ${baseline}: <b>${(p.data[2] * 100).toFixed(1)} pp</b>`,
    },
    grid: { left: 110, right: 30, top: 20, bottom: 50 },
    xAxis: {
      type: "category",
      data: delta.modulations,
      splitArea: { show: true },
      axisLabel: AXIS_LABEL,
    },
    yAxis: {
      type: "category",
      data: delta.models,
      splitArea: { show: true },
      axisLabel: AXIS_LABEL,
    },
    visualMap: {
      min: -maxAbs,
      max: maxAbs,
      calculable: true,
      orient: "horizontal",
      left: "center",
      bottom: 0,
      inRange: { color: DIVERGING },
      formatter: (v: number) => `${(v * 100).toFixed(0)}pp`,
    },
    series: [
      {
        type: "heatmap",
        data,
        label: {
          show: true,
          formatter: (p: HeatmapPoint) => {
            const pp = p.data[2] * 100;
            if (pp === 0) return "0";
            return `${pp > 0 ? "+" : ""}${pp.toFixed(1)}`;
          },
          ...CELL_LABEL,
        },
      },
    ],
  };
}

export function barAccuracyOption(
  summary: ComboSummary[],
  benchmark: string
) {
  const sub = summary.filter((s) => s.benchmark === benchmark);
  const models = [...new Set(sub.map((s) => s.model))].sort();
  const modulations = [...new Set(sub.map((s) => s.modulation))].sort();
  const series = modulations.map((mod, i) => ({
    name: mod,
    type: "bar",
    itemStyle: {
      color: PRISM_COLORS[i % PRISM_COLORS.length],
      borderRadius: [4, 4, 0, 0],
    },
    label: {
      show: true,
      position: "top",
      formatter: (p: BarLabelPoint) => `${(p.value * 100).toFixed(0)}%`,
      fontSize: 11,
      fontFamily: "'Fragment Mono', ui-monospace, monospace",
    },
    data: models.map((m) => {
      const hit = sub.find((s) => s.model === m && s.modulation === mod);
      return hit ? hit.accuracy : 0;
    }),
  }));
  return {
    tooltip: { trigger: "axis", valueFormatter: (v: number) => `${(v * 100).toFixed(1)}%` },
    legend: { top: 0, type: "scroll" },
    grid: { left: 50, right: 20, top: 40, bottom: 40 },
    xAxis: { type: "category", data: models, axisLabel: AXIS_LABEL },
    yAxis: {
      type: "value",
      min: 0,
      max: 1,
      axisLabel: { formatter: (v: number) => `${(v * 100).toFixed(0)}%` },
    },
    series,
  };
}

export function scatterParetoOption(summary: ComboSummary[]) {
  const byModel = new Map<string, ComboSummary[]>();
  for (const s of summary) {
    if (s.totalTokens == null) continue;
    if (!byModel.has(s.model)) byModel.set(s.model, []);
    byModel.get(s.model)!.push(s);
  }
  const models = [...byModel.keys()].sort();
  const series = models.map((m, i) => ({
    name: m,
    type: "scatter",
    symbolSize: (d: ScatterPoint["data"]) => Math.sqrt(d[2]) * 4 + 6,
    itemStyle: {
      color: PRISM_COLORS[i % PRISM_COLORS.length],
      opacity: 0.85,
      shadowBlur: 4,
      shadowColor: "rgba(0,0,0,0.15)",
    },
    data: byModel.get(m)!.map((s) => [
      s.totalTokens,
      s.accuracy,
      s.samples,
      s.modulation,
    ]),
  }));
  return {
    tooltip: {
      formatter: (p: ScatterPoint) => {
        const [tokens, accuracy, samples, modulation] = p.data;
        return `${p.seriesName} · ${modulation}<br/>Accuracy: <b>${(accuracy * 100).toFixed(1)}%</b><br/>Total Tokens: ${tokens.toLocaleString()}<br/>n = ${samples}`;
      },
    },
    legend: { top: 0, type: "scroll" },
    grid: { left: 60, right: 20, top: 40, bottom: 50 },
    xAxis: {
      type: "value",
      name: "Total Tokens",
      nameLocation: "middle",
      nameGap: 30,
      axisLabel: {
        ...AXIS_LABEL,
        formatter: (value: number) => value.toLocaleString(),
      },
    },
    yAxis: {
      type: "value",
      name: "Accuracy",
      min: 0,
      max: 1,
      axisLabel: { formatter: (v: number) => `${(v * 100).toFixed(0)}%` },
    },
    series,
  };
}
