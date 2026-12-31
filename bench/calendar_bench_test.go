package main

import (
	"fmt"
	"strings"
	"testing"
)

type EthiopianDate struct {
	Year  int64
	Month int64
	Day   int64
}

func gregorianToJDN(year, month, day int64) int64 {
	a := (14 - month) / 12
	y := year + 4800 - a
	m := month + 12*a - 3
	return day + (153*m+2)/5 + 365*y + y/4 - y/100 + y/400 - 32045
}

func toEthiopian(year, month, day int64) EthiopianDate {
	jdn := gregorianToJDN(year, month, day)
	r := (jdn - 1723856) % 1461
	n := (r % 365) + 365*(r/1460)
	ethYear := 4*((jdn-1723856)/1461) + r/365 - r/1460
	ethMonth := (n / 30) + 1
	ethDay := (n % 30) + 1
	return EthiopianDate{Year: ethYear, Month: ethMonth, Day: ethDay}
}

func TestCalendar(t *testing.T) {
	d := toEthiopian(2026, 12, 31)
	if d.Year != 2019 || d.Month != 4 || d.Day != 22 {
		t.Fatalf("unexpected date: %+v", d)
	}
	var b strings.Builder
	b.WriteString(fmt.Sprintf("<h1>Tahsas %d, %d E.C.</h1>", d.Day, d.Year))
	if !strings.Contains(b.String(), "2019 E.C.") {
		t.Fatal("missing year")
	}
}
