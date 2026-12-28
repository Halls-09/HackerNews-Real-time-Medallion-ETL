"use client";

import * as React from "react";
import * as RechartsPrimitive from "recharts";
import { cn } from "@/lib/utils";

const THEMES = { light: "", dark: ".dark" } as const;

export type ChartConfig = {
  [k in string]: {
    label?: React.ReactNode;
    icon?: React.ComponentType;
  } & (
    | { color?: string; theme?: never }
    | { color?: never; theme: Record<keyof typeof THEMES, string> }
  );
};

type ChartContextProps = {
  config: ChartConfig;
};

const ChartContext = React.createContext<ChartContextProps | null>(null);

function useChart() {
  const context = React.useContext(ChartContext);
  if (!context) {
    throw new Error("useChart must be used within a <ChartContainer />");
  }
  return context;
}

const ChartContainer = React.forwardRef<
  HTMLDivElement,
  React.ComponentProps<"div"> & {
    config: ChartConfig;
    children: React.ComponentProps<typeof RechartsPrimitive.ResponsiveContainer>["children"];
  }
>(({ id, className, children, config, ...props }, ref) => {
  const uniqueId = React.useId();
  const chartId = `chart-${id || uniqueId.replace(/:/g, "")}`;

  return (
    <ChartContext.Provider value={{ config }}>
      <div
        data-chart={chartId}
        ref={ref}
        className={cn(
          "flex aspect-video justify-center text-xs [&_.recharts-cartesian-axis-tick_text]:fill-neutral-500 dark:[&_.recharts-cartesian-axis-tick_text]:fill-neutral-400 [&_.recharts-cartesian-grid_line[stroke='#ccc']]:stroke-neutral-200/70 dark:[&_.recharts-cartesian-grid_line[stroke='#ccc']]:stroke-neutral-800/80 [&_.recharts-curve.recharts-tooltip-cursor]:stroke-neutral-300 dark:[&_.recharts-curve.recharts-tooltip-cursor]:stroke-neutral-700 [&_.recharts-rectangle.recharts-tooltip-cursor]:fill-neutral-100/80 dark:[&_.recharts-rectangle.recharts-tooltip-cursor]:fill-neutral-800/60 [&_.recharts-surface]:outline-none",
          className
        )}
        {...props}
      >
        <ChartStyle id={chartId} config={config} />
        <RechartsPrimitive.ResponsiveContainer>{children}</RechartsPrimitive.ResponsiveContainer>
      </div>
    </ChartContext.Provider>
  );
});
ChartContainer.displayName = "ChartContainer";

function ChartStyle({ id, config }: { id: string; config: ChartConfig }) {
  const colorConfig = Object.entries(config).filter(([, cfg]) => cfg.theme || cfg.color);
  if (!colorConfig.length) return null;

  return (
    <style
      dangerouslySetInnerHTML={{
        __html: Object.entries(THEMES)
          .map(
            ([theme, prefix]) => `
${prefix} [data-chart=${id}] {
${colorConfig
  .map(([key, itemConfig]) => {
    const color =
      itemConfig.theme?.[theme as keyof typeof itemConfig.theme] || itemConfig.color;
    return color ? `  --color-${key}: ${color};` : null;
  })
  .filter(Boolean)
  .join("\n")}
}`
          )
          .join("\n"),
      }}
    />
  );
}

const ChartTooltip = RechartsPrimitive.Tooltip;

interface TooltipPayloadItem {
  name?: string;
  dataKey?: string | number;
  value?: number | string;
  color?: string;
  payload?: Record<string, unknown>;
}

interface ChartTooltipContentProps extends React.ComponentProps<"div"> {
  active?: boolean;
  payload?: TooltipPayloadItem[];
  label?: string | number;
  hideLabel?: boolean;
  indicator?: "dot" | "line";
  labelFormatter?: (value: unknown) => React.ReactNode;
}

const ChartTooltipContent = React.forwardRef<HTMLDivElement, ChartTooltipContentProps>(
  ({ active, payload, label, className, hideLabel = false, indicator = "dot", labelFormatter }, ref) => {
    const { config } = useChart();

    if (!active || !payload?.length) {
      return null;
    }

    const formattedLabel = labelFormatter ? labelFormatter(label) : label;

    return (
      <div
        ref={ref}
        className={cn(
          "grid min-w-[9rem] gap-1.5 rounded-2xl border border-black/[0.08] bg-white/95 px-3.5 py-2.5 text-xs shadow-lg backdrop-blur-md dark:border-white/[0.12] dark:bg-neutral-900/95",
          className
        )}
      >
        {!hideLabel && formattedLabel !== undefined && (
          <div className="font-semibold text-neutral-900 dark:text-neutral-100">
            {formattedLabel}
          </div>
        )}
        <div className="grid gap-1">
          {payload.map((item, idx) => {
            const key = String(item.dataKey || item.name || "value");
            const itemConfig = config[key];
            const indicatorColor =
              item.color ||
              (item.payload && typeof item.payload.fill === "string"
                ? item.payload.fill
                : undefined) ||
              itemConfig?.color ||
              "#0071e3";

            return (
              <div key={`${key}-${idx}`} className="flex items-center justify-between gap-4">
                <div className="flex items-center gap-2 text-neutral-500 dark:text-neutral-400">
                  <span
                    className={cn(
                      "shrink-0 rounded-full",
                      indicator === "dot" ? "h-2 w-2" : "h-2.5 w-1"
                    )}
                    style={{ backgroundColor: indicatorColor }}
                  />
                  <span>{itemConfig?.label || item.name || key}</span>
                </div>
                <span className="font-mono font-semibold tabular-nums text-neutral-900 dark:text-neutral-100">
                  {typeof item.value === "number" ? item.value.toLocaleString() : item.value}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    );
  }
);
ChartTooltipContent.displayName = "ChartTooltipContent";

export { ChartContainer, ChartTooltip, ChartTooltipContent };
