export function formatSignedPercent(value, locale = "en-US", digits = 2) {
  if (value === null || value === undefined || value === "") return "—";
  const numericValue = Number(value);
  if (!Number.isFinite(numericValue)) return "—";
  const formatted = new Intl.NumberFormat(locale || "en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
    signDisplay: "always",
  }).format(numericValue);
  return `${formatted}%`;
}
