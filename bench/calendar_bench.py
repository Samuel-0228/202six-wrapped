def gregorian_to_jdn(year: int, month: int, day: int) -> int:
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def to_ethiopian(year: int, month: int, day: int) -> tuple[int, int, int]:
    jdn = gregorian_to_jdn(year, month, day)
    r = (jdn - 1723856) % 1461
    n = (r % 365) + 365 * (r // 1460)
    eth_year = 4 * ((jdn - 1723856) // 1461) + r // 365 - r // 1460
    eth_month = (n // 30) + 1
    eth_day = (n % 30) + 1
    return eth_year, eth_month, eth_day


d = to_ethiopian(2026, 12, 31)
assert d == (2019, 4, 22)
html = f"<h1>Tahsas {d[2]}, {d[0]} E.C.</h1>"
assert "2019 E.C." in html
