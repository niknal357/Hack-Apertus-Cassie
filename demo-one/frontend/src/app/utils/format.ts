/**
 * Formats a number with Swiss apostrophe thousands separators, e.g. 1240 -> "1'240.00".
 */
export function formatSwissNumber(value: number, decimals = 2): string {
  if (!Number.isFinite(value)) {
    return '0.00';
  }
  const negative = value < 0;
  const fixed = Math.abs(value).toFixed(decimals);
  const [intPart, decPart] = fixed.split('.');
  const grouped = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, "'");
  const signed = negative ? `-${grouped}` : grouped;
  return decPart !== undefined ? `${signed}.${decPart}` : signed;
}

/**
 * Formats an amount with currency prefix: "CHF 1'240" for whole francs, "CHF 1'240.50" otherwise,
 * the same way the amounts in the other cards are written.
 */
export function formatSwissCurrency(value: number, currency = 'CHF'): string {
  const curr = (currency || 'CHF').trim();
  const isWhole = Number.isFinite(value) && Math.abs(value - Math.round(value)) < 1e-6;
  return `${curr} ${formatSwissNumber(value, isWhole ? 0 : 2)}`;
}

/**
 * Formats a metric value for progress bars (strips .00 for whole numbers).
 */
export function formatSwissMetric(value: number, unit?: string): string {
  if (!Number.isFinite(value)) {
    return unit ? `0 ${unit}` : '0';
  }
  const isWhole = Math.abs(value - Math.round(value)) < 1e-6;
  const formatted = formatSwissNumber(value, isWhole ? 0 : 2);
  if (!unit) {
    return formatted;
  }
  const trimmed = unit.trim();
  if (trimmed.toUpperCase() === 'CHF') {
    return `CHF ${formatted}`;
  }
  return `${formatted} ${trimmed}`;
}
