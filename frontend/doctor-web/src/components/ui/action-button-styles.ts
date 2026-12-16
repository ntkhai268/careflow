const base = "inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border text-center font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary-600 disabled:cursor-not-allowed disabled:opacity-50";
const regular = "min-h-9 px-3.5 py-1.5 text-xs";
const compact = "min-h-8 px-2.5 py-1 text-xs";

export const actionButtonStyles = {
  primary: `${base} ${regular} border-transparent bg-primary-600 text-white hover:bg-primary-700`,
  secondary: `${base} ${regular} border-card-border bg-white text-foreground hover:border-primary-300 hover:bg-primary-50`,
  compact: `${base} ${compact} border-card-border bg-white text-foreground hover:border-primary-300 hover:bg-primary-50`,
  quiet: `${base} ${compact} border-transparent text-primary-700 hover:bg-primary-50`,
  danger: `${base} ${regular} border-danger/30 bg-white text-danger hover:border-danger hover:bg-danger-light`,
  dangerCompact: `${base} ${compact} border-transparent text-danger hover:bg-danger-light`,
};
