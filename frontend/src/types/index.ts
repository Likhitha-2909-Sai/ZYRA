export type SentimentLabel = "positive" | "negative" | "neutral" | "mixed";

export interface UserProfile {
  user_id: string;
  email: string;
  phone_number?: string | null;
  username?: string | null;
  display_name?: string | null;
  preferred_language: string;
  theme_preference: "light" | "dark" | "system";
  created_at: string;
}

export interface ServerSettings {
  preferred_language: string;
  theme_preference: "light" | "dark" | "system";
  username?: string | null;
  display_name?: string | null;
  llm_provider: string;
  llm_model: string;
  llm_configured: boolean;
  firebase_configured: boolean;
}

export interface Phase {
  phase_id: string;
  event_id: string;
  phase_name: string;
  phase_order: number;
  phase_date?: string | null;
  created_at: string;
}

export interface WorkshopEvent {
  event_id: string;
  organization_id: string;
  title: string;
  description?: string | null;
  event_type: string;
  event_date?: string | null;
  created_at: string;
  phases: Phase[];
}

export interface UploadRecord {
  upload_id: string;
  user_id: string;
  event_id: string;
  phase_id?: string | null;
  filename: string;
  file_type: string;
  file_size_bytes: number;
  file_hash: string;
  processing_status: string;
  progress_message?: string | null;
  error_message?: string | null;
  detected_columns?: string[] | null;
  column_mapping?: Record<string, unknown> | null;
  row_count: number;
  valid_count: number;
  invalid_count: number;
  duplicate_count: number;
  upload_date: string;
  is_duplicate_file?: boolean;
  event_title?: string | null;
  phase_name?: string | null;
  latest_analysis_id?: string | null;
}

export interface UploadPreview {
  upload: UploadRecord;
  columns: string[];
  suggested_mapping: Record<string, string | boolean | null>;
  mapping_ambiguous: boolean;
  preview_rows: Record<string, string>[];
  total_rows: number;
}

export interface AspectResult {
  aspect: string;
  total: number;
  positive: number;
  negative: number;
  neutral: number;
  positive_pct: number;
  negative_pct: number;
  neutral_pct: number;
  sample_quotes?: string[];
}

export interface ThemeDetailItem {
  theme_name: string;
  description?: string;
  frequency: number;
  percentage: number;
  sentiment_distribution: Record<SentimentLabel, number>;
  representative_feedback: Array<{ text: string; sentiment: string; language: string }>;
  main_insights: string[];
}

export interface ComplaintItem {
  title: string;
  category: string;
  description: string;
  severity: "high" | "medium" | "low";
  affected_count: number;
  related_aspect?: string;
  supporting_feedback: string[];
}

export interface HighlightItem {
  title: string;
  category: string;
  description: string;
  positive_count: number;
  supporting_feedback: string[];
}

export interface SuggestionItem {
  category: string;
  frequency: number;
  summary: string;
  supporting_feedback: string[];
  recommended_action: string;
}

export interface RecommendationItem {
  title: string;
  explanation: string;
  related_theme: string;
  supporting_feedback: string[];
  frequency_of_concern: number;
  priority: "high" | "medium" | "low";
  suggested_action: string;
}

export interface FeedbackSample {
  feedback_id: string;
  question?: string;
  original_response: string;
  translated_response?: string | null;
  language: string;
  overall_sentiment: SentimentLabel;
  sentiment_confidence?: number;
  aspect_sentiments: Array<{
    aspect: string;
    sentiment: string;
    confidence: number;
    supporting_text?: string;
  }>;
  assigned_theme?: string | null;
  participant_name?: string | null;
}

export interface AnalysisData {
  analysis_id: string;
  upload_id: string;
  event_id?: string | null;
  event_title: string;
  phase_id?: string | null;
  phase_name?: string | null;
  filename: string;
  upload_date?: string | null;
  overall_summary: string;
  sentiment_results: {
    total: number;
    counts: Record<SentimentLabel, number>;
    percentages: Record<SentimentLabel, number>;
  };
  theme_results: ThemeDetailItem[];
  aspect_results: AspectResult[];
  complaint_results: ComplaintItem[];
  highlight_results: HighlightItem[];
  suggestion_results: SuggestionItem[];
  keyword_results: {
    keywords: Array<{ word: string; count: number }>;
    phrases: Array<{ phrase: string; count: number }>;
  };
  temporal_results: {
    has_temporal_data: boolean;
    timeline: Array<{
      date: string;
      total: number;
      positive: number;
      negative: number;
      neutral: number;
      mixed: number;
      positive_pct: number;
      negative_pct: number;
    }>;
    theme_timeline: Array<Record<string, string | number>>;
  };
  recommendations: RecommendationItem[];
  language_distribution: Array<{ language: string; count: number }>;
  target_language: string;
  llm_provider?: string;
  llm_model?: string;
  analysis_limitations?: string;
  status: string;
  created_at: string;
  filtered_feedback_count?: number;
  feedback_samples?: FeedbackSample[];
}

export interface ComparisonData {
  comparison_id: string;
  title: string;
  comparison_type: "events" | "phases";
  motive?: string;
  event_ids: string[];
  analysis_ids: string[];
  comparison_results: {
    comparison_type: string;
    motive?: string;
    series: Array<{
      analysis_id: string;
      event_id: string;
      label: string;
      sample_size: number;
      positive_pct: number;
      negative_pct: number;
      neutral_pct: number;
      mixed_pct: number;
      complaint_count: number;
      complaint_mentions: number;
      complaint_rate_pct: number;
      top_complaints: string[];
    }>;
    common_themes: string[];
    emerging_themes: string[];
    disappearing_themes: string[];
    theme_heatmap: Array<Record<string, string | number>>;
    aspect_comparison: Array<Record<string, string | number>>;
    written_summary: string;
    improvements: string[];
    declines?: string[];
    meaningful_differences?: string[];
    remaining_issues: string[];
    recommendations: Array<{
      title: string;
      priority: string;
      rationale: string;
      suggested_action: string;
    }>;
    conclusion?: string;
  };
  created_at: string;
}

export interface GeneratedReport {
  report_id: string;
  analysis_id?: string | null;
  comparison_id?: string | null;
  report_type: "analysis" | "comparison";
  language: string;
  filename?: string;
  generated_at: string;
}

export interface ChatMessage {
  chat_id: string;
  message: string;
  response: string;
  sources?: Array<{
    feedback_id: string;
    sentiment?: string;
    theme?: string;
    language?: string;
    original_response: string;
    score?: number;
  }>;
  created_at: string;
}
