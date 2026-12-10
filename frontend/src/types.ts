export type Locale = "en-GB" | "ar-SA";
export type Direction = "ltr" | "rtl";

export interface ApiEnvelope<T> {
  request_id: string;
  data: T;
  meta: { api_version: string };
}

export interface ApiErrorEnvelope {
  request_id: string;
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
  };
}

export interface Capabilities {
  local_only: boolean;
  features: Record<string, boolean>;
  deferred_dependencies: boolean;
}

export interface DashboardSummary {
  data_status: string;
  selected_company_count: number | null;
  approved_source_count: number | null;
  metrics: Array<{ label: string; value: string | number | null; status: string }>;
  capabilities: Record<string, boolean>;
  notice: string;
}

export interface LocaleOption {
  locale: Locale;
  config_key: string;
  language: string;
  direction: Direction;
  date_locale: string;
}
