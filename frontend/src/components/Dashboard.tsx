"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  Download,
  Globe,
  Menu,
  Moon,
  Play,
  RefreshCw,
  Search,
  Sun,
  X,
} from "lucide-react";
import {
  DomainBarChart,
  HourlyActivityChart,
  QualityGauge,
  ScoreBarChart,
} from "@/components/Charts";
import {
  CardsSkeleton,
  OverviewSkeleton,
  TableSkeleton,
} from "@/components/ui/skeleton";
import {
  fetchOverview,
  fetchSnapshots,
  fetchStories,
  triggerPipelineRun,
} from "@/lib/api";
import { DICTIONARY, type Locale } from "@/lib/i18n";
import type { DashboardOverview, LakeSnapshot, Story } from "@/types/api";

type ViewId = "overview" | "stories" | "quality" | "anomalies" | "runs";
const VIEW_ORDER: ViewId[] = ["overview", "stories", "quality", "anomalies", "runs"];

function formatUtc(iso: string | null | undefined): string {
  if (!iso) return "—";
  return iso.replace("T", " ").replace("Z", "");
}

export default function Dashboard() {
  const [view, setView] = useState<ViewId>("overview");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [darkMode, setDarkMode] = useState(false);
  const [locale, setLocale] = useState<Locale>("en");

  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [stories, setStories] = useState<Story[]>([]);
  const [snapshots, setSnapshots] = useState<LakeSnapshot[]>([]);

  const [initialLoading, setInitialLoading] = useState(true);
  const [storiesLoading, setStoriesLoading] = useState(true);
  const [runningMode, setRunningMode] = useState<"live" | "replay" | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("ALL");
  const [sortBy, setSortBy] = useState("score");

  const t = DICTIONARY[locale];

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    setTimeout(() => {
      setToast((prev) => (prev === msg ? null : prev));
    }, 3800);
  }, []);

  useEffect(() => {
    const savedTheme = localStorage.getItem("hn_theme");
    const isDark = savedTheme === "dark";
    setDarkMode(isDark);
    document.documentElement.classList.toggle("dark", isDark);

    const savedLang = localStorage.getItem("hn_lang");
    if (savedLang === "th" || savedLang === "en") {
      setLocale(savedLang);
    }
  }, []);

  const toggleTheme = () => {
    const next = !darkMode;
    setDarkMode(next);
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("hn_theme", next ? "dark" : "light");
  };

  const toggleLocale = () => {
    const next: Locale = locale === "en" ? "th" : "en";
    setLocale(next);
    localStorage.setItem("hn_lang", next);
  };

  const loadOverviewAndSnapshots = useCallback(async () => {
    try {
      setErrorMsg(null);
      const [ov, snaps] = await Promise.all([fetchOverview(), fetchSnapshots()]);
      setOverview(ov);
      setSnapshots(snaps.snapshots);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? `${err.message} — ${t.backendError}` : t.backendError
      );
    } finally {
      setInitialLoading(false);
    }
  }, [t.backendError]);

  const loadStoriesData = useCallback(async () => {
    setStoriesLoading(true);
    try {
      const res = await fetchStories({ search, category, sortBy, order: "desc", limit: 150 });
      setStories(res.items);
    } catch {
      // Handled by main overview error banner
    } finally {
      setStoriesLoading(false);
    }
  }, [search, category, sortBy]);

  useEffect(() => {
    loadOverviewAndSnapshots();
  }, [loadOverviewAndSnapshots]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadStoriesData();
    }, 180);
    return () => clearTimeout(timer);
  }, [loadStoriesData]);

  const handleRunPipeline = async (mode: "live" | "replay") => {
    setRunningMode(mode);
    showToast(t.toastRunning(mode));
    try {
      const summary = await triggerPipelineRun(mode, 35);
      showToast(
        t.toastDone(summary.run_id, summary.status, summary.loaded_count, summary.anomalies_detected)
      );
      await Promise.all([loadOverviewAndSnapshots(), loadStoriesData()]);
    } catch (err) {
      showToast(`Error: ${err instanceof Error ? err.message : "Failed"}`);
    } finally {
      setRunningMode(null);
    }
  };

  const kpis = overview?.kpis;
  const meta = t.views[view];

  return (
    <div className="min-h-screen bg-[#f5f5f7] text-[#1d1d1f] transition-colors duration-300 dark:bg-[#000000] dark:text-[#f5f5f7]">
      {/* Apple-style Frosted Glass Top Navigation */}
      <header className="sticky top-0 z-30 border-b border-black/[0.06] bg-white/75 backdrop-blur-xl dark:border-white/[0.08] dark:bg-black/75">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          {/* Brand */}
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#1d1d1f] text-[11px] font-semibold tracking-tight text-white dark:bg-white dark:text-black">
              DP
            </div>
            <span className="text-sm font-semibold tracking-tight">{t.brandSub}</span>
          </div>

          {/* Desktop Segmented Navigation */}
          <nav
            aria-label="Primary navigation"
            className="hidden items-center gap-1 rounded-full bg-black/[0.04] p-1 dark:bg-white/[0.08] md:flex"
          >
            {VIEW_ORDER.map((id) => {
              const active = view === id;
              return (
                <button
                  key={id}
                  onClick={() => setView(id)}
                  className={`rounded-full px-3.5 py-1 text-xs font-medium transition-all ${
                    active
                      ? "bg-white text-[#1d1d1f] shadow-xs dark:bg-neutral-800 dark:text-white"
                      : "text-neutral-500 hover:text-[#1d1d1f] dark:text-neutral-400 dark:hover:text-white"
                  }`}
                >
                  {t.views[id].label}
                </button>
              );
            })}
          </nav>

          {/* Right Controls */}
          <div className="flex items-center gap-2">
            <a
              href="/docs"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden items-center gap-1 rounded-full px-2.5 py-1.5 text-xs font-medium text-neutral-500 transition hover:text-[#0071e3] dark:text-neutral-400 lg:inline-flex"
            >
              {t.apiDocs}
              <ArrowUpRight className="h-3.5 w-3.5" />
            </a>

            {/* EN / TH Language Switcher */}
            <button
              onClick={toggleLocale}
              className="inline-flex h-8 items-center gap-1.5 rounded-full border border-black/[0.08] bg-white/80 px-2.5 text-[11px] font-semibold text-neutral-700 transition hover:border-[#0071e3] dark:border-white/[0.12] dark:bg-neutral-900 dark:text-neutral-200"
              aria-label="Switch language"
              title="Switch English / ไทย"
            >
              <Globe className="h-3.5 w-3.5 text-neutral-500 dark:text-neutral-400" />
              <span>{locale === "en" ? "EN" : "ไทย"}</span>
            </button>

            <button
              onClick={toggleTheme}
              className="flex h-8 w-8 items-center justify-center rounded-full border border-black/[0.08] bg-white/80 text-neutral-600 transition hover:text-[#1d1d1f] dark:border-white/[0.12] dark:bg-neutral-900 dark:text-neutral-300 dark:hover:text-white"
              aria-label="Toggle theme"
              title="Switch Light / Dark"
            >
              {darkMode ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            </button>

            <button
              onClick={() => setMobileNavOpen((prev) => !prev)}
              className="flex h-8 w-8 items-center justify-center rounded-full border border-black/[0.08] bg-white/80 text-neutral-700 dark:border-white/[0.12] dark:bg-neutral-900 dark:text-neutral-200 md:hidden"
              aria-label="Toggle menu"
            >
              {mobileNavOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Mobile Drawer Menu */}
        {mobileNavOpen && (
          <div className="border-t border-black/[0.06] bg-white/95 px-4 py-3 backdrop-blur-xl dark:border-white/[0.08] dark:bg-neutral-950/95 md:hidden">
            <div className="flex flex-wrap gap-1.5">
              {VIEW_ORDER.map((id) => (
                <button
                  key={id}
                  onClick={() => {
                    setView(id);
                    setMobileNavOpen(false);
                  }}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                    view === id
                      ? "bg-[#0071e3] text-white"
                      : "bg-black/[0.04] text-neutral-600 dark:bg-white/[0.08] dark:text-neutral-300"
                  }`}
                >
                  {t.views[id].label}
                </button>
              ))}
            </div>
          </div>
        )}
      </header>

      {/* Main Container */}
      <main className="mx-auto max-w-6xl px-4 pt-10 pb-20 sm:px-6">
        {/* Minimal Hero Header */}
        <section className="mb-10 flex flex-col justify-between gap-6 sm:flex-row sm:items-end">
          <div className="max-w-2xl">
            <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-black/[0.06] bg-white px-3 py-1 text-[11px] font-medium text-neutral-600 shadow-2xs dark:border-white/[0.1] dark:bg-neutral-900 dark:text-neutral-300">
              <span
                className={`h-2 w-2 rounded-full ${
                  kpis?.last_run_status === "FAILED"
                    ? "bg-rose-500"
                    : kpis?.last_run_status === "DEGRADED"
                    ? "bg-amber-500"
                    : "bg-emerald-500"
                }`}
              />
              <span>
                {t.pipelinePrefix} · {kpis ? kpis.last_run_status : t.connecting}
              </span>
            </div>
            <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
              {meta.title}
            </h1>
            <p className="mt-2 text-sm text-neutral-500 dark:text-neutral-400 sm:text-base">
              {meta.subtitle}
            </p>
          </div>

          {/* Primary Actions */}
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => handleRunPipeline("replay")}
              disabled={runningMode !== null}
              className="inline-flex items-center gap-1.5 rounded-full border border-black/[0.1] bg-white px-4 py-2 text-xs font-medium text-[#1d1d1f] transition hover:bg-neutral-50 disabled:opacity-50 dark:border-white/[0.14] dark:bg-neutral-900 dark:text-white dark:hover:bg-neutral-800"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${runningMode === "replay" ? "animate-spin" : ""}`} />
              {t.replayLake}
            </button>
            <button
              onClick={() => handleRunPipeline("live")}
              disabled={runningMode !== null}
              className="inline-flex items-center gap-1.5 rounded-full bg-[#0071e3] px-4 py-2 text-xs font-medium text-white transition hover:bg-[#0077ed] disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              {runningMode === "live" ? t.syncing : t.runLiveEtl}
            </button>
          </div>
        </section>

        {/* Error Alert */}
        {errorMsg && (
          <div className="mb-8 flex items-center gap-3 rounded-2xl border border-rose-500/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-600 dark:text-rose-400">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Views with Skeleton Loading */}
        {initialLoading || runningMode !== null ? (
          view === "stories" ? (
            <AppleCard title={t.cards.curatedTitle} subtitle={t.cards.loadingRecords}>
              <TableSkeleton rows={7} />
            </AppleCard>
          ) : view === "anomalies" ? (
            <CardsSkeleton count={4} />
          ) : (
            <OverviewSkeleton />
          )
        ) : (
          <>
            {/* VIEW 1: OVERVIEW */}
            {view === "overview" && overview && (
              <div className="space-y-6">
                <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
                  <MetricCard
                    label={t.kpi.stories}
                    value={String(overview.kpis.total_stories)}
                    sub={`${overview.kpis.unique_domains} ${t.kpi.domainsSuffix}`}
                  />
                  <MetricCard
                    label={t.kpi.avgScore}
                    value={String(overview.kpis.avg_score)}
                    sub={`${t.kpi.peakPrefix} ${overview.kpis.max_score}`}
                  />
                  <MetricCard
                    label={t.kpi.qualityGate}
                    value={`${overview.kpis.latest_quality_score}%`}
                    sub={t.kpi.checksPassed}
                    tone="ok"
                  />
                  <MetricCard
                    label={t.kpi.anomalies}
                    value={String(overview.kpis.latest_anomalies)}
                    sub={t.kpi.anomalySub}
                    tone="warn"
                  />
                  <MetricCard
                    label={t.kpi.comments}
                    value={overview.kpis.total_comments.toLocaleString()}
                    sub={`${overview.kpis.unique_authors} ${t.kpi.authorsSuffix}`}
                  />
                  <MetricCard
                    label={t.kpi.executions}
                    value={String(overview.kpis.total_runs)}
                    sub={formatUtc(overview.kpis.last_run_at)}
                  />
                </div>

                <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                  <AppleCard title={t.cards.topDomainsTitle} subtitle={t.cards.topDomainsSub}>
                    <DomainBarChart
                      items={overview.top_domains}
                      label={t.charts.storiesLabel}
                      emptyText={t.charts.noData}
                    />
                  </AppleCard>

                  <AppleCard title={t.cards.scoreDistTitle} subtitle={t.cards.scoreDistSub}>
                    <ScoreBarChart
                      items={overview.score_distribution}
                      label={t.charts.storiesLabel}
                      emptyText={t.charts.noData}
                    />
                  </AppleCard>
                </div>

                <AppleCard title={t.cards.hourlyTitle} subtitle={t.cards.hourlySub}>
                  <HourlyActivityChart
                    items={overview.hourly_activity}
                    label={t.charts.storiesPublished}
                    emptyText={t.charts.noData}
                  />
                </AppleCard>
              </div>
            )}

            {/* VIEW 2: WAREHOUSE */}
            {view === "stories" && (
              <AppleCard
                title={t.cards.curatedTitle}
                subtitle={t.cards.curatedSub}
                action={
                  <a
                    href="/api/stories/export.csv"
                    className="inline-flex items-center gap-1.5 rounded-full border border-black/[0.08] bg-[#f5f5f7] px-3.5 py-1.5 text-xs font-medium text-[#1d1d1f] transition hover:bg-neutral-200/70 dark:border-white/[0.12] dark:bg-neutral-800 dark:text-white"
                  >
                    <Download className="h-3.5 w-3.5" />
                    {t.exportCsv}
                  </a>
                }
              >
                <div className="mb-5 flex flex-wrap items-center gap-2.5">
                  <div className="relative min-w-[220px] flex-1 sm:max-w-xs">
                    <Search className="pointer-events-none absolute top-2.5 left-3.5 h-4 w-4 text-neutral-400" />
                    <input
                      type="search"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      placeholder={t.searchPlaceholder}
                      className="w-full rounded-full border border-black/[0.08] bg-[#f5f5f7] py-2 pr-4 pl-10 text-xs outline-none transition focus:border-[#0071e3] focus:bg-white dark:border-white/[0.1] dark:bg-neutral-800/80 dark:focus:bg-neutral-900"
                    />
                  </div>

                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="rounded-full border border-black/[0.08] bg-[#f5f5f7] px-3.5 py-2 text-xs font-medium outline-none focus:border-[#0071e3] dark:border-white/[0.1] dark:bg-neutral-800/80"
                  >
                    <option value="ALL">{t.allCategories}</option>
                    <option value="External Link">External Link</option>
                    <option value="Show HN">Show HN</option>
                    <option value="Ask HN">Ask HN</option>
                    <option value="Tell HN">Tell HN</option>
                    <option value="Jobs / Hiring">Jobs / Hiring</option>
                    <option value="Discussion">Discussion</option>
                  </select>

                  <select
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value)}
                    className="rounded-full border border-black/[0.08] bg-[#f5f5f7] px-3.5 py-2 text-xs font-medium outline-none focus:border-[#0071e3] dark:border-white/[0.1] dark:bg-neutral-800/80"
                  >
                    <option value="score">{t.sortScore}</option>
                    <option value="comments">{t.sortComments}</option>
                    <option value="engagement_ratio">{t.sortEngagement}</option>
                    <option value="published_at">{t.sortTime}</option>
                  </select>

                  <span className="ml-auto font-mono text-xs text-neutral-400">
                    {stories.length} {t.rows}
                  </span>
                </div>

                {storiesLoading ? (
                  <TableSkeleton rows={6} />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-left text-sm">
                      <thead>
                        <tr className="border-b border-black/[0.06] text-[11px] font-medium uppercase tracking-wider text-neutral-400 dark:border-white/[0.08]">
                          <th className="py-3 pr-4">{t.table.story}</th>
                          <th className="px-3 py-3">{t.table.domain}</th>
                          <th className="px-3 py-3">{t.table.category}</th>
                          <th className="px-3 py-3 text-right">{t.table.score}</th>
                          <th className="px-3 py-3 text-right">{t.table.comments}</th>
                          <th className="px-3 py-3 text-right">{t.table.engage}</th>
                          <th className="py-3 pl-3 text-right">{t.table.published}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-black/[0.05] dark:divide-white/[0.06]">
                        {stories.map((s) => (
                          <tr
                            key={s.id}
                            className="transition hover:bg-black/[0.02] dark:hover:bg-white/[0.03]"
                          >
                            <td className="max-w-md py-3.5 pr-4">
                              {s.url ? (
                                <a
                                  href={s.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="font-medium text-[#1d1d1f] transition hover:text-[#0071e3] dark:text-white dark:hover:text-[#2997ff]"
                                >
                                  {s.title}
                                </a>
                              ) : (
                                <span className="font-medium">{s.title}</span>
                              )}
                              <div className="mt-0.5 text-xs text-neutral-400">
                                {t.by} {s.by}
                              </div>
                            </td>
                            <td className="px-3 py-3.5">
                              <span className="rounded-full bg-black/[0.04] px-2.5 py-1 font-mono text-[11px] text-neutral-600 dark:bg-white/[0.08] dark:text-neutral-300">
                                {s.domain}
                              </span>
                            </td>
                            <td className="px-3 py-3.5">
                              <span className="rounded-full bg-[#0071e3]/10 px-2.5 py-1 text-[11px] font-medium text-[#0071e3] dark:text-[#2997ff]">
                                {s.story_category}
                              </span>
                            </td>
                            <td className="px-3 py-3.5 text-right font-mono font-semibold tabular-nums">
                              {s.score}
                            </td>
                            <td className="px-3 py-3.5 text-right font-mono tabular-nums text-neutral-600 dark:text-neutral-300">
                              {s.comments}
                            </td>
                            <td className="px-3 py-3.5 text-right font-mono text-xs tabular-nums text-neutral-500">
                              {s.engagement_ratio}%
                            </td>
                            <td className="whitespace-nowrap py-3.5 pl-3 text-right font-mono text-xs text-neutral-400">
                              {formatUtc(s.published_at)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </AppleCard>
            )}

            {/* VIEW 3: QUALITY GATE */}
            {view === "quality" && overview && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-[300px_1fr]">
                <AppleCard title={t.cards.gateScoreTitle} subtitle={t.cards.gateScoreSub}>
                  {overview.latest_quality ? (
                    <div className="flex flex-col items-center py-2 text-center">
                      <QualityGauge
                        score={overview.latest_quality.quality_score}
                        passed={overview.latest_quality.overall_passed}
                        passedLabel={t.charts.gatePassed}
                        blockedLabel={t.charts.gateBlocked}
                      />
                      <div className="mt-4 space-y-1 text-xs text-neutral-500 dark:text-neutral-400">
                        <p>
                          {t.runPrefix}{" "}
                          <code className="font-mono text-[#1d1d1f] dark:text-white">
                            {overview.latest_quality.run_id}
                          </code>
                        </p>
                        <p>
                          {t.assertionsPassedOf(
                            overview.latest_quality.passed_checks,
                            overview.latest_quality.total_checks
                          )}
                        </p>
                        <p>{formatUtc(overview.latest_quality.created_at)}</p>
                      </div>
                    </div>
                  ) : (
                    <p className="text-sm text-neutral-400">{t.charts.noData}</p>
                  )}
                </AppleCard>

                <AppleCard title={t.cards.assertionsTitle} subtitle={t.cards.assertionsSub}>
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-left text-sm">
                      <thead>
                        <tr className="border-b border-black/[0.06] text-[11px] font-medium uppercase tracking-wider text-neutral-400 dark:border-white/[0.08]">
                          <th className="py-3 pr-3">{t.table.assertion}</th>
                          <th className="px-3 py-3">{t.table.result}</th>
                          <th className="px-3 py-3 text-right">{t.table.observed}</th>
                          <th className="px-3 py-3 text-right">{t.table.threshold}</th>
                          <th className="py-3 pl-3">{t.table.details}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-black/[0.05] dark:divide-white/[0.06]">
                        {(overview.latest_quality?.checks ?? []).map((c) => (
                          <tr key={c.check_name}>
                            <td className="py-3 pr-3 font-mono text-xs font-medium">
                              {c.check_name}
                            </td>
                            <td className="px-3 py-3">
                              <span
                                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                                  c.passed
                                    ? "bg-emerald-500/12 text-emerald-600 dark:text-emerald-400"
                                    : "bg-rose-500/12 text-rose-600 dark:text-rose-400"
                                }`}
                              >
                                <CheckCircle2 className="h-3 w-3" />
                                {c.passed ? t.table.pass : t.table.fail}
                              </span>
                            </td>
                            <td className="px-3 py-3 text-right font-mono text-xs">
                              {c.metric_value}
                            </td>
                            <td className="px-3 py-3 text-right font-mono text-xs text-neutral-400">
                              {c.threshold}
                            </td>
                            <td className="py-3 pl-3 text-xs text-neutral-500 dark:text-neutral-400">
                              {c.details}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </AppleCard>
              </div>
            )}

            {/* VIEW 4: ANOMALIES */}
            {view === "anomalies" && overview && (
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {overview.anomalies.length === 0 ? (
                  <AppleCard title={t.cards.allClearTitle} subtitle={t.cards.allClearSub}>
                    <p className="text-sm text-neutral-500">{t.cards.allClearBody}</p>
                  </AppleCard>
                ) : (
                  overview.anomalies.map((a) => (
                    <article
                      key={`${a.story_id}-${a.z_score}`}
                      className="rounded-3xl border border-black/[0.06] bg-white p-6 shadow-2xs transition hover:shadow-md dark:border-white/[0.08] dark:bg-neutral-900"
                    >
                      <div className="mb-3 flex items-center justify-between gap-2">
                        <span
                          className={`rounded-full px-3 py-1 text-[11px] font-semibold tracking-wide ${
                            a.severity === "HIGH"
                              ? "bg-rose-500/12 text-rose-600 dark:text-rose-400"
                              : "bg-amber-500/12 text-amber-600 dark:text-amber-400"
                          }`}
                        >
                          {a.severity} · {t.severitySuffix}
                        </span>
                        <span className="font-mono text-xs text-neutral-400">{a.domain}</span>
                      </div>
                      <h3 className="text-base font-semibold tracking-tight">{a.title}</h3>
                      <p className="mt-1.5 text-xs leading-relaxed text-neutral-500 dark:text-neutral-400">
                        {a.reason}
                      </p>
                      <div className="mt-5 grid grid-cols-4 gap-2 rounded-2xl bg-[#f5f5f7] p-3 text-center dark:bg-neutral-800/70">
                        <div>
                          <div className="text-[10px] text-neutral-400">{t.table.score}</div>
                          <div className="font-mono text-xs font-semibold">{a.score}</div>
                        </div>
                        <div>
                          <div className="text-[10px] text-neutral-400">{t.table.comments}</div>
                          <div className="font-mono text-xs font-semibold">{a.comments}</div>
                        </div>
                        <div>
                          <div className="text-[10px] text-neutral-400">Z-Score</div>
                          <div className="font-mono text-xs font-semibold">{a.z_score}σ</div>
                        </div>
                        <div>
                          <div className="text-[10px] text-neutral-400">IF Score</div>
                          <div className="font-mono text-xs font-semibold">{a.anomaly_score}</div>
                        </div>
                      </div>
                    </article>
                  ))
                )}
              </div>
            )}

            {/* VIEW 5: RUNS & LINEAGE */}
            {view === "runs" && overview && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1.6fr_1fr]">
                <AppleCard title={t.cards.auditTitle} subtitle={t.cards.auditSub}>
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-left text-sm">
                      <thead>
                        <tr className="border-b border-black/[0.06] text-[11px] font-medium uppercase tracking-wider text-neutral-400 dark:border-white/[0.08]">
                          <th className="py-3 pr-3">{t.table.runId}</th>
                          <th className="px-3 py-3">{t.table.mode}</th>
                          <th className="px-3 py-3">{t.table.status}</th>
                          <th className="px-3 py-3 text-right">{t.table.loaded}</th>
                          <th className="px-3 py-3 text-right">{t.table.duration}</th>
                          <th className="py-3 pl-3 text-right">{t.table.finished}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-black/[0.05] dark:divide-white/[0.06]">
                        {overview.recent_runs.map((r) => (
                          <tr key={r.run_id}>
                            <td className="py-3 pr-3 font-mono text-xs">{r.run_id}</td>
                            <td className="px-3 py-3 font-mono text-xs uppercase text-neutral-500">
                              {r.mode}
                            </td>
                            <td className="px-3 py-3">
                              <span
                                className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                                  r.status === "SUCCESS"
                                    ? "bg-emerald-500/12 text-emerald-600 dark:text-emerald-400"
                                    : r.status === "DEGRADED"
                                    ? "bg-amber-500/12 text-amber-600 dark:text-amber-400"
                                    : "bg-rose-500/12 text-rose-600 dark:text-rose-400"
                                }`}
                              >
                                {r.status}
                              </span>
                            </td>
                            <td className="px-3 py-3 text-right font-mono text-xs">
                              {r.loaded_count}
                            </td>
                            <td className="px-3 py-3 text-right font-mono text-xs text-neutral-500">
                              {r.duration_ms} ms
                            </td>
                            <td className="whitespace-nowrap py-3 pl-3 text-right font-mono text-xs text-neutral-400">
                              {formatUtc(r.finished_at)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </AppleCard>

                <AppleCard title={t.cards.lakeTitle} subtitle={t.cards.lakeSub}>
                  <ul className="space-y-2.5">
                    {snapshots.map((snap) => (
                      <li
                        key={snap.file_name}
                        className="flex items-center justify-between gap-3 rounded-2xl bg-[#f5f5f7] px-4 py-3 font-mono text-xs dark:bg-neutral-800/70"
                      >
                        <span className="truncate">{snap.file_name}</span>
                        <span className="shrink-0 text-neutral-400">{snap.size_kb} KB</span>
                      </li>
                    ))}
                  </ul>
                </AppleCard>
              </div>
            )}
          </>
        )}
      </main>

      {/* Subtle Apple-style Floating Toast */}
      {toast && (
        <div className="fixed bottom-6 left-1/2 z-50 flex -translate-x-1/2 items-center gap-2.5 rounded-full bg-[#1d1d1f]/90 px-5 py-2.5 text-xs font-medium text-white shadow-xl backdrop-blur-md dark:bg-white/95 dark:text-black">
          <Activity className="h-3.5 w-3.5 text-[#2997ff] dark:text-[#0071e3]" />
          <span>{toast}</span>
        </div>
      )}
    </div>
  );
}

function MetricCard({
  label,
  value,
  sub,
  tone,
}: {
  label: string;
  value: string;
  sub: string;
  tone?: "ok" | "warn";
}) {
  const valueTone =
    tone === "ok"
      ? "text-emerald-600 dark:text-emerald-400"
      : tone === "warn"
      ? "text-amber-600 dark:text-amber-400"
      : "text-[#1d1d1f] dark:text-white";

  return (
    <article className="rounded-3xl border border-black/[0.06] bg-white p-5 shadow-2xs transition hover:shadow-sm dark:border-white/[0.08] dark:bg-neutral-900">
      <p className="text-xs font-medium text-neutral-500 dark:text-neutral-400">{label}</p>
      <p className={`mt-2 text-2xl font-semibold tracking-tight tabular-nums ${valueTone}`}>
        {value}
      </p>
      <p className="mt-1 truncate text-[11px] text-neutral-400">{sub}</p>
    </article>
  );
}

function AppleCard({
  title,
  subtitle,
  action,
  children,
}: {
  title: string;
  subtitle: string;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <article className="rounded-3xl border border-black/[0.06] bg-white p-6 shadow-2xs dark:border-white/[0.08] dark:bg-neutral-900">
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold tracking-tight">{title}</h2>
          <p className="mt-0.5 text-xs text-neutral-500 dark:text-neutral-400">{subtitle}</p>
        </div>
        {action}
      </div>
      {children}
    </article>
  );
}
