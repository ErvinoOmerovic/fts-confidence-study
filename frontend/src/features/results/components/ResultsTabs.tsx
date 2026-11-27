import { Tabs } from "@mantine/core";
import {
  IconBug,
  IconChartBar,
  IconClock,
  IconList,
  IconSearch,
  IconTarget,
} from "@tabler/icons-react";
import type { SampleRow } from "../../../lib/types";
import { ComparePanel } from "../panels/ComparePanel";
import { ErrorsPanel } from "../panels/ErrorsPanel";
import { ExplorerPanel } from "../panels/ExplorerPanel";
import { HeatPanel } from "../panels/HeatPanel";
import { OverviewPanel } from "../panels/OverviewPanel";
import { PerfPanel } from "../panels/PerfPanel";

export function ResultsTabs({
  rows,
  selBenchmarks,
  selModulations,
  value,
  onChange,
  onRunDeleted,
}: {
  rows: SampleRow[];
  selBenchmarks: string[];
  selModulations: string[];
  value: string;
  onChange: (value: string | null) => void;
  onRunDeleted: () => void;
}) {
  return (
    <Tabs value={value} onChange={onChange} variant="default">
      <Tabs.List mb="lg" grow={false} className="prism-results-tabs">
        <Tabs.Tab value="overview" leftSection={<IconList size={16} />}>
          Overview
        </Tabs.Tab>
        <Tabs.Tab value="heat" leftSection={<IconTarget size={16} />}>
          Robustness Heatmap
        </Tabs.Tab>
        <Tabs.Tab value="compare" leftSection={<IconChartBar size={16} />}>
          Comparison
        </Tabs.Tab>
        <Tabs.Tab value="perf" leftSection={<IconClock size={16} />}>
          Performance
        </Tabs.Tab>
        <Tabs.Tab value="errors" leftSection={<IconBug size={16} />}>
          Errors
        </Tabs.Tab>
        <Tabs.Tab value="explore" leftSection={<IconSearch size={16} />}>
          Explorer
        </Tabs.Tab>
      </Tabs.List>

      <Tabs.Panel value="overview">
        <OverviewPanel rows={rows} onRunDeleted={onRunDeleted} />
      </Tabs.Panel>
      <Tabs.Panel value="heat">
        <HeatPanel
          rows={rows}
          selBenchmarks={selBenchmarks}
          selModulations={selModulations}
        />
      </Tabs.Panel>
      <Tabs.Panel value="compare">
        <ComparePanel rows={rows} selBenchmarks={selBenchmarks} />
      </Tabs.Panel>
      <Tabs.Panel value="perf">
        <PerfPanel rows={rows} />
      </Tabs.Panel>
      <Tabs.Panel value="errors">
        <ErrorsPanel rows={rows} />
      </Tabs.Panel>
      <Tabs.Panel value="explore">
        <ExplorerPanel
          rows={rows}
          selBenchmarks={selBenchmarks}
          selModulations={selModulations}
        />
      </Tabs.Panel>
    </Tabs>
  );
}
