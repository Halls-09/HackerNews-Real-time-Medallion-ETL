"use client";

import React from "react";
import { cn } from "@/lib/utils";

export function Skeleton({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "animate-pulse rounded-2xl bg-neutral-200/80 dark:bg-neutral-800/80",
        className
      )}
      {...props}
    />
  );
}

export function OverviewSkeleton() {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
        {Array.from({ length: 6 }).map((_, idx) => (
          <div
            key={idx}
            className="rounded-3xl border border-black/[0.06] bg-white p-5 dark:border-white/[0.08] dark:bg-neutral-900"
          >
            <Skeleton className="h-3 w-20 rounded-full" />
            <Skeleton className="mt-4 h-8 w-24 rounded-xl" />
            <Skeleton className="mt-3 h-3 w-28 rounded-full" />
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {[0, 1].map((idx) => (
          <div
            key={idx}
            className="rounded-3xl border border-black/[0.06] bg-white p-6 dark:border-white/[0.08] dark:bg-neutral-900"
          >
            <Skeleton className="h-5 w-44 rounded-lg" />
            <Skeleton className="mt-2 h-3.5 w-64 rounded-full" />
            <Skeleton className="mt-6 h-64 w-full rounded-2xl" />
          </div>
        ))}
      </div>

      <div className="rounded-3xl border border-black/[0.06] bg-white p-6 dark:border-white/[0.08] dark:bg-neutral-900">
        <Skeleton className="h-5 w-56 rounded-lg" />
        <Skeleton className="mt-2 h-3.5 w-72 rounded-full" />
        <Skeleton className="mt-6 h-60 w-full rounded-2xl" />
      </div>
    </div>
  );
}

export function TableSkeleton({ rows = 6 }: { rows?: number }) {
  return (
    <div className="space-y-3 py-2">
      {Array.from({ length: rows }).map((_, idx) => (
        <div
          key={idx}
          className="flex items-center justify-between gap-4 rounded-2xl border border-black/[0.04] bg-neutral-50/70 px-4 py-3.5 dark:border-white/[0.05] dark:bg-neutral-800/40"
        >
          <div className="flex-1 space-y-2">
            <Skeleton className="h-4 w-3/4 rounded-md" />
            <Skeleton className="h-3 w-1/3 rounded-full" />
          </div>
          <Skeleton className="hidden h-6 w-20 rounded-full sm:block" />
          <Skeleton className="h-5 w-14 rounded-md" />
        </div>
      ))}
    </div>
  );
}

export function CardsSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="rounded-3xl border border-black/[0.06] bg-white p-5 dark:border-white/[0.08] dark:bg-neutral-900"
        >
          <div className="flex items-center justify-between">
            <Skeleton className="h-5 w-28 rounded-full" />
            <Skeleton className="h-5 w-24 rounded-full" />
          </div>
          <Skeleton className="mt-4 h-5 w-5/6 rounded-lg" />
          <Skeleton className="mt-2 h-4 w-2/3 rounded-md" />
          <div className="mt-5 flex gap-4">
            <Skeleton className="h-4 w-16 rounded-md" />
            <Skeleton className="h-4 w-20 rounded-md" />
            <Skeleton className="h-4 w-16 rounded-md" />
          </div>
        </div>
      ))}
    </div>
  );
}
