import datetime, html, json, os, re, sys, urllib.request

URL = "https://www.mkica.org/prayer-times/"
OUT = "prayer-times.json"


def t24(s):
    m = re.match(r"\s*(\d{1,2}):(\d{2})\s*([AP]M)", s, re.I)
    if not m:
        return ""
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
    return "%02d%s" % (h, m.group(2))


def parts(cell):
    cell = re.sub(r"<br\s*/?>", "|", cell, flags=re.I)
    cell = html.unescape(re.sub(r"<[^>]+>", " ", cell))
    out = [re.sub(r"\s+", " ", p).strip() for p in cell.split("|")]
    return [p for p in out if p]


def bi(cell):
    p = parts(cell)
    return (t24(p[0]) if p else "", t24(p[1]) if len(p) > 1 else "")


def parse(page):
    days = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S | re.I):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S | re.I)
        if len(cells) < 7:
            continue
        d = parts(cells[0])
        if not d:
            continue
        txt = d[0].replace(",", "")
        date = None
        for fmt in ("%A %b %d %Y", "%A %B %d %Y"):
            try:
                date = datetime.datetime.strptime(txt, fmt).date()
                break
            except ValueError:
                pass
        if not date:
            continue
        f, s, dh, a, m, i = (bi(c) for c in cells[1:7])
        rec = [f[0], f[1], s[0], dh[0], dh[1], a[0], a[1], m[0], i[0], i[1]]
        if all(rec[k] for k in (0, 2, 3, 5, 7, 8)):
            days[date.isoformat()] = rec
    return days


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (home-dashboard)"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    new = parse(page)
    if len(new) < 20:
        print("Only %d days found; page layout may have changed. Keeping old file." % len(new))
        sys.exit(1)
    old = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as fh:
            old = json.load(fh).get("days", {})
    merged = dict(old)
    merged.update(new)
    if merged == old:
        print("No changes.")
        return
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"updated": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
                   "days": dict(sorted(merged.items()))}, fh, indent=0)
    print("Updated %d days." % len(new))


if __name__ == "__main__":
    main()
