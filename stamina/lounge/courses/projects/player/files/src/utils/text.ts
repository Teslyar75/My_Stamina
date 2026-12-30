const NAMED: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " " };

/** Jamendo отдаёт названия с HTML-кодами: «Bessonn&amp;sa». */
export function decodeEntities(s: string): string {
  return s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (all, code: string) => {
    if (code[0] !== "#") return NAMED[code.toLowerCase()] ?? all;
    const n = /^#x/i.test(code) ? parseInt(code.slice(2), 16) : Number(code.slice(1));
    return n > 0 && n <= 0x10ffff ? String.fromCodePoint(n) : all;
  });
}

/** Client ID Jamendo — короткая строка из букв и цифр; вставленное с пробелами чистим. */
export function cleanClientId(raw: string): string {
  const id = raw.replace(/\s+/g, "");
  return /^[0-9a-z]{6,40}$/i.test(id) ? id : "";
}
