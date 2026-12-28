"use client";

import React from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  RadialBar,
  RadialBarChart,
  XAxis,
  YAxis,
} from "recharts";
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "@/components/ui/chart";
import type { DomainStat, HourlyActivity, ScoreBucket } from "@/types/api";

const domainConfig: ChartConfig = {
  story_count: {
    label: "Stories",
    color: "#0071e3",
  },
};

const scoreConfig: ChartConfig = {
  count: {
    label: "Stories",
    color: "#34c759",
  },
};

const hourlyConfig: ChartConfig = {
  story_count: {
    label: "Stories Published",
    color: "#0071e3",
  },
};

const qualityConfig: ChartConfig = {
  score: {
    label: "Quality Score",
    color: "#34c759",
  },
};

export function DomainBarChart({
  items,
  label = "Stories",
  emptyText = "No domain data available.",
}: {
  items: DomainStat[];
  label?: string;
  emptyText?: string;
}) {
  if (!items.length) {
    return <p className="py-12 text-center text-sm text-neutral-400">{emptyText}</p>;
  }

  return (
    <ChartContainer
      config={{ story_count: { label, color: "#0071e3" } }}
      className="h-[260px] w-full aspect-auto"
    >
      <BarChart
        data={items}
        layout="vertical"
        margin={{ top: 4, right: 16, left: 4, bottom: 4 }}
      >
        <CartesianGrid horizontal={false} strokeDasharray="3 3" stroke="#ccc" />
        <YAxis
          dataKey="domain"
          type="category"
          tickLine={false}
          axisLine={false}
          width={126}
          tick={{ fontSize: 11 }}
        />
        <XAxis dataKey="story_count" type="number" hide />
        <ChartTooltip
          cursor={{ fill: "rgba(0, 113, 227, 0.06)" }}
          content={<ChartTooltipContent />}
        />
        <Bar
          dataKey="story_count"
          fill="var(--color-story_count)"
          radius={[0, 8, 8, 0]}
          barSize={18}
        />
      </BarChart>
    </ChartContainer>
  );
}

export function ScoreBarChart({
  items,
  label = "Stories",
  emptyText = "No score distribution data.",
}: {
  items: ScoreBucket[];
  label?: string;
  emptyText?: string;
}) {
  if (!items.length) {
    return <p className="py-12 text-center text-sm text-neutral-400">{emptyText}</p>;
  }

  return (
    <ChartContainer
      config={{ count: { label, color: "#34c759" } }}
      className="h-[260px] w-full aspect-auto"
    >
      <BarChart data={items} margin={{ top: 12, right: 12, left: -12, bottom: 4 }}>
        <CartesianGrid vertical={false} strokeDasharray="3 3" stroke="#ccc" />
        <XAxis
          dataKey="bucket"
          tickLine={false}
          axisLine={false}
          tickMargin={10}
          tick={{ fontSize: 11 }}
        />
        <YAxis tickLine={false} axisLine={false} allowDecimals={false} tick={{ fontSize: 11 }} />
        <ChartTooltip
          cursor={{ fill: "rgba(52, 199, 89, 0.08)" }}
          content={<ChartTooltipContent />}
        />
        <Bar dataKey="count" fill="var(--color-count)" radius={[10, 10, 0, 0]} maxBarSize={44} />
      </BarChart>
    </ChartContainer>
  );
}

export function HourlyActivityChart({
  items,
  label = "Stories Published",
  emptyText = "No hourly activity data.",
}: {
  items: HourlyActivity[];
  label?: string;
  emptyText?: string;
}) {
  if (!items.length) {
    return <p className="py-12 text-center text-sm text-neutral-400">{emptyText}</p>;
  }

  const formatted = items.map((h) => ({
    ...h,
    label: `${String(h.hour).padStart(2, "0")}:00`,
  }));

  return (
    <ChartContainer
      config={{ story_count: { label, color: "#0071e3" } }}
      className="h-[240px] w-full aspect-auto"
    >
      <AreaChart data={formatted} margin={{ top: 12, right: 12, left: -16, bottom: 0 }}>
        <defs>
          <linearGradient id="appleBlueFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#0071e3" stopOpacity={0.32} />
            <stop offset="95%" stopColor="#0071e3" stopOpacity={0.01} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} strokeDasharray="3 3" stroke="#ccc" />
        <XAxis
          dataKey="label"
          tickLine={false}
          axisLine={false}
          interval={2}
          tickMargin={10}
          tick={{ fontSize: 11 }}
        />
        <YAxis tickLine={false} axisLine={false} allowDecimals={false} tick={{ fontSize: 11 }} />
        <ChartTooltip content={<ChartTooltipContent indicator="line" />} />
        <Area
          type="monotone"
          dataKey="story_count"
          stroke="var(--color-story_count)"
          strokeWidth={2.5}
          fill="url(#appleBlueFill)"
          activeDot={{ r: 5, strokeWidth: 0, fill: "#0071e3" }}
        />
      </AreaChart>
    </ChartContainer>
  );
}

export function QualityGauge({
  score,
  passed,
  passedLabel = "Gate Passed",
  blockedLabel = "Gate Blocked",
}: {
  score: number;
  passed: boolean;
  passedLabel?: string;
  blockedLabel?: string;
}) {
  const fill = passed ? "#34c759" : "#ff3b30";
  const data = [{ name: "score", value: Math.min(Math.max(score, 0), 100), fill }];

  return (
    <div className="relative mx-auto flex h-[180px] w-[180px] items-center justify-center">
      <ChartContainer config={qualityConfig} className="h-[180px] w-[180px] aspect-square">
        <RadialBarChart
          data={data}
          startAngle={90}
          endAngle={-270}
          innerRadius={64}
          outerRadius={82}
        >
          <PolarAngleAxis type="number" domain={[0, 100]} angleAxisId={0} tick={false} />
          <RadialBar background={{ fill: "rgba(128,128,128,0.14)" }} dataKey="value" cornerRadius={12} />
        </RadialBarChart>
      </ChartContainer>
      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-semibold tracking-tight text-neutral-900 dark:text-white">
          {score}%
        </span>
        <span
          className={`mt-0.5 text-[11px] font-medium tracking-wide ${
            passed ? "text-emerald-600 dark:text-emerald-400" : "text-rose-500"
          }`}
        >
          {passed ? passedLabel : blockedLabel}
        </span>
      </div>
    </div>
  );
}
