/** "2026-11-02" → "11.02" */
export const shortDate = (iso: string) => `${Number(iso.slice(5, 7))}.${iso.slice(8, 10)}`
