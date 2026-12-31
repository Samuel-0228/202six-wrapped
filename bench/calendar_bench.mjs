import assert from "node:assert/strict";

function gregorianToJdn(year, month, day) {
  const a = Math.trunc((14 - month) / 12);
  const y = year + 4800 - a;
  const m = month + 12 * a - 3;
  return (
    day +
    Math.trunc((153 * m + 2) / 5) +
    365 * y +
    Math.trunc(y / 4) -
    Math.trunc(y / 100) +
    Math.trunc(y / 400) -
    32045
  );
}

function toEthiopian(year, month, day) {
  const jdn = gregorianToJdn(year, month, day);
  const r = (jdn - 1723856) % 1461;
  const n = (r % 365) + 365 * Math.trunc(r / 1460);
  const ethYear = 4 * Math.trunc((jdn - 1723856) / 1461) + Math.trunc(r / 365) - Math.trunc(r / 1460);
  const ethMonth = Math.trunc(n / 30) + 1;
  const ethDay = (n % 30) + 1;
  return { year: ethYear, month: ethMonth, day: ethDay };
}

const d = toEthiopian(2026, 12, 31);
assert.equal(d.year, 2019);
assert.equal(d.month, 4);
assert.equal(d.day, 22);
const html = `<h1>Tahsas ${d.day}, ${d.year} E.C.</h1>`;
assert.ok(html.includes("2019 E.C."));
