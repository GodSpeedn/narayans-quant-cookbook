export interface MathBlock {
  label: string;
  latex: string;
  explanation: string;
}

export interface ChefVariation {
  title: string;
  thesis: string;
  tweak: string;
}

export interface PaperReference {
  authors: string;
  year: number;
  title: string;
  venue: string;
  url: string;
  takeaway: string;
}

export interface ParamOption {
  value: string;
  label: string;
}

export interface ParamControl {
  key: string;
  label: string;
  options: ParamOption[];
  default: string;
}

export interface SummaryMetrics {
  totalReturn: number;
  cagr: number;
  volatility: number;
  sharpe: number;
  sortino: number;
  calmar: number;
  maxDrawdown: number;
  turnover: number;
  winRate: number;
  profitFactor: number;
  deflatedSharpe: number;
  observations: number;
}

export interface EquityPoint {
  date: string;
  equity: number;
  grossEquity: number;
  benchmark: number;
  drawdown: number;
}

export interface BacktestScenario {
  benchmarkSummary: SummaryMetrics;
  costSummaries: Record<string, SummaryMetrics>;
  costSeries: Record<string, EquityPoint[]>;
  // Optional strategy-specific diagnostics
  pairDiagnostics?: Array<{ date: string; zScore: number; hedgeRatio: number; spread: number }>;
  cointPValue?: number;
  quintiles?: Array<{ quintile: string; annualReturnPct: number }>;
  icDecay?: Array<{ horizon: string; meanIcPct: number; icir: number }>;
  eventStudy?: {
    curve: Array<{
      day: number;
      positiveCarPct: number;
      neutralCarPct: number;
      negativeCarPct: number;
      spreadCarPct: number;
    }>;
    counts: Record<string, number>;
  };
  vrpSeries?: Array<{ date: string; iv: number; rv: number; vrp: number }>;
  riskContributions?: Array<{ asset: string; weightPct: number; riskPct: number }>;
  allocation?: Array<{ asset: string; weightPct: number }>;
  frontier?: Array<{ volPct: number; retPct: number }>;
  regimeTimeline?: Array<{ date: string; spyPrice: number; crisisProbPct: number }>;
  mlDiagnostics?: {
    inSampleCorrPct: number;
    oosIcPct: number;
    featureImportance: Array<{ feature: string; importancePct: number }>;
  };
}

export interface StrategyRecipe {
  number: string;
  slug: string;
  title: string;
  chapter: string;
  chapter_slug: string;
  tagline: string;
  asset_class: string;
  horizon: string;
  complexity: string;
  math_tools: string[];
  alpha_source: string;
  capacity: string;
  typical_turnover: string;
  skew_profile: string;
  key_failure_mode: string;
  lab_type: string;
  intuition: string[];
  math_blocks: MathBlock[];
  warnings: string[];
  variations: ChefVariation[];
  papers: PaperReference[];
  param_controls: ParamControl[];
  provenance: string;
  universe: string[];
  code: string;
  labData: {
    scenarios?: Record<string, BacktestScenario>;
    scree?: Array<{ factor: string; variancePct: number }>;
    presets?: Record<string, unknown>;
    baseline?: Record<string, unknown>;
  };
}

export interface StrategyIndexItem {
  number: string;
  slug: string;
  title: string;
  chapter: string;
  chapter_slug: string;
  tagline: string;
  asset_class: string;
  horizon: string;
  complexity: string;
  math_tools: string[];
  alpha_source: string;
  capacity: string;
  typical_turnover: string;
  skew_profile: string;
  key_failure_mode: string;
  lab_type: string;
  provenance: string;
  papers: PaperReference[];
  variationsCount: number;
  headlineSharpe: number | null;
  headlineCagr: number | null;
  headlineMaxDrawdown: number | null;
}

export interface CookbookManifest {
  generatedAt: string;
  totalStrategies: number;
  strategies: StrategyIndexItem[];
}
