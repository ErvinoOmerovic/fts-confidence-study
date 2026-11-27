import { Box, Card, Stack, Text, Title, useMantineColorScheme } from "@mantine/core";
import { BarChart, HeatmapChart, ScatterChart } from "echarts/charts";
import {
  GridComponent,
  LegendComponent,
  TooltipComponent,
  VisualMapComponent,
} from "echarts/components";
import * as echarts from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import ReactEChartsCore from "echarts-for-react/esm/core";

echarts.use([
  BarChart,
  HeatmapChart,
  ScatterChart,
  GridComponent,
  LegendComponent,
  TooltipComponent,
  VisualMapComponent,
  CanvasRenderer,
]);

interface ChartCardProps {
  title: string;
  subtitle?: string;
  option: any;
  height?: number;
}

export function ChartCard({ title, subtitle, option, height = 360 }: ChartCardProps) {
  const { colorScheme } = useMantineColorScheme();
  return (
    <Card>
      <Stack gap={4} mb="sm">
        <Title order={5}>{title}</Title>
        {subtitle && (
          <Text size="xs" c="dimmed">
            {subtitle}
          </Text>
        )}
      </Stack>
      <Box role="img" aria-label={subtitle ? `${title}. ${subtitle}` : title}>
        <ReactEChartsCore
          echarts={echarts}
          option={option}
          style={{ height, width: "100%" }}
          theme={colorScheme === "dark" ? "dark" : undefined}
          notMerge
          lazyUpdate
        />
      </Box>
    </Card>
  );
}
