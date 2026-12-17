/** Small formatting helpers shared by the backend and the UI Kit frontend. */
export function formatMoney(amount, currency) {
  if (typeof amount !== 'number' || Number.isNaN(amount)) return null;
  const fixed = amount.toFixed(2);
  if (!currency) return fixed;
  return /^[A-Z]{3}$/.test(currency) ? `${fixed} ${currency}` : `${currency}${fixed}`;
}
