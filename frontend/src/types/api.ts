export interface KPIs {
  total_stories: number;
  avg_score: number;
  max_score: number;
  total_comments: number;
  unique_domains: number;
  unique_authors: number;
  total_runs: number;
  latest_quality_score: number;
  latest_anomalies: number;
  last_run_status: "SUCCESS" | "DEGRADED" | "FAILED" | "IDLE";
  last_run_at: string | null;
}

export interface DomainStat {
  domain: string;
  story_count: number;
  avg_score: number;
  total_comments: number;
}

export interface HourlyActivity {
  hour: number;
  story_count: number;
  avg_score: number;
}

export interface ScoreBucket {
  bucket: string;
  count: number;
}

export interface QualityCheck {
  check_name: string;
  passed: boolean;
  severity: "CRITICAL" | "WARNING" | "INFO";
  metric_value: string;
  threshold: string;
  details: string;
}

export interface QualityReport {
  run_id: string;
  overall_passed: boolean;
  quality_score: number;
  total_checks: number;
  passed_checks: number;
  checks: QualityCheck[];
  created_at: string;
}

export interface AnomalyAlert {
  id?: number;
  run_id?: string;
  story_id: number;
  title: string;
  by: string;
  domain: string;
  score: number;
  comments: number;
  anomaly_score: number;
  z_score: number;
  reason: string;
  severity: "HIGH" | "MEDIUM";
  detected_at?: string;
}

export interface PipelineRun {
  run_id: string;
  mode: "live" | "replay";
  status: "SUCCESS" | "DEGRADED" | "FAILED";
  started_at: string;
  finished_at: string;
  duration_ms: number;
  extracted_count: number;
  transformed_count: number;
  loaded_count: number;
  quality_score: number;
  anomalies_detected: number;
  lake_file: string | null;
  error_message: string | null;
}

export interface Story {
  id: number;
  title: string;
  by: string;
  score: number;
  comments: number;
  published_at: string;
  published_hour: number;
  url: string;
  domain: string;
  story_category: string;
  engagement_ratio: number;
  first_seen_at: string;
  last_updated_at: string;
  last_run_id: string;
}

export interface LakeSnapshot {
  file_name: string;
  size_kb: number;
  modified_at: number;
}

export interface DashboardOverview {
  kpis: KPIs;
  top_domains: DomainStat[];
  hourly_activity: HourlyActivity[];
  score_distribution: ScoreBucket[];
  recent_runs: PipelineRun[];
  latest_quality: QualityReport | null;
  anomalies: AnomalyAlert[];
}
