"""Build weekly respiratory virus surveillance for Europe from ECDC's ERVISS data on GitHub.

Source: https://github.com/EU-ECDC/Respiratory_viruses_weekly_data (data/sentinelTestsDetectionsPositivity.csv,
data/ILIARIRates.csv), published weekly by the European Centre for Disease Prevention and Control.

Since its 18 December 2026 release ECDC's files carry most rows twice: the previous release's row next to the
current one. Where the two agree we keep one; where they differ we keep the value that differs from the previous
release (the revision). The build fetches earlier releases from the repository history to do this, back to a
release without doubled rows, and stops if any doubled row cannot be resolved that way.

Writes data/sentinel-positivity.csv and data/consultation-rates.csv. Standard library only.
Run: python3 scripts/build.py
"""
import csv
import datetime
import io
import json
import os
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "EU-ECDC/Respiratory_viruses_weekly_data"
UA = "datahub-commons-refresh/1.0 (+https://github.com/datasets; hello@datahub.io)"


def get(url):
    headers = {"User-Agent": UA}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]  # Actions runners share an IP; avoids the anonymous rate limit
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8")


def releases(path, n=10):
    """Shas of the newest commits that changed a data file, newest first."""
    commits = json.loads(get(f"https://api.github.com/repos/{REPO}/commits?path={path}&per_page={n}"))
    return [c["sha"] for c in commits]


def norm_sub(ptype, sub):
    return "total" if sub in ("total", "NA", ptype) else sub


def num(v):
    return "" if v in ("", "NA") else v


def pos_key(r):
    assert r["survtype"] == "primary care sentinel" and r["age"] == "total", (r["survtype"], r["age"])
    return (r["countryname"], r["yearweek"], r["pathogen"], r["pathogentype"], norm_sub(r["pathogentype"], r["pathogensubtype"]), r["indicator"])


def ili_key(r):
    return (r["countryname"], r["yearweek"], r["indicator"].replace("consultationrate", ""), r["age"])


_texts = {}


def text_at(path, sha):
    if (path, sha) not in _texts:
        _texts[(path, sha)] = get(f"https://raw.githubusercontent.com/{REPO}/{sha}/{path}")
    return _texts[(path, sha)]


def resolve(path, keyfn, shas, i=0):
    """Release shas[i] of an ERVISS file as ({key: value}, base), with doubled rows resolved.

    A doubled row whose two values agree is kept once. Where they differ, one is the previous release's value
    and the other the revision, so we keep the one that differs from the previous release, itself resolved
    the same way, recursing back to a release without doubled rows (base, also returned). Commits that
    republish an identical file are skipped. The build stops rather than guess if many kept values revert to
    the value in base or in the release before the previous one while the previous release had moved on: that
    pattern would mean ECDC's old copy is not simply the previous release, and needs a look."""
    text = text_at(path, shas[i])
    groups = defaultdict(list)
    for r in csv.DictReader(io.StringIO(text)):
        groups[keyfn(r)].append(num(r["value"]))
    conflicts = {k for k, v in groups.items() if len(set(v)) > 1}
    out = {k: v[0] for k, v in groups.items() if k not in conflicts}
    base = out
    if conflicts:
        j = i + 1
        while j < len(shas) and text_at(path, shas[j]) == text:
            j += 1
        if j >= len(shas):
            raise SystemExit(f"{path}: doubled rows go back further than {len(shas)} releases")
        prev, base = resolve(path, keyfn, shas, j)
        # the release before the previous one, to catch an old copy older than the previous release
        m = j + 1
        while m < len(shas) and text_at(path, shas[m]) == text_at(path, shas[j]):
            m += 1
        older = resolve(path, keyfn, shas, m)[0] if m < len(shas) else {}
        reverts = []
        for k in conflicts:
            distinct = list(dict.fromkeys(groups[k]))
            new = [v for v in distinct if v != prev.get(k)]
            if len(distinct) != 2 or len(new) != 1:
                raise SystemExit(f"{path}: cannot resolve doubled row {k}: {groups[k]}, previous {prev.get(k)!r}")
            if any(k in ref and new[0] == ref[k] and prev.get(k) != ref[k] for ref in (base, older)):
                reverts.append(k)
            out[k] = new[0]
        # A few revisions back to an earlier value are normal; most of them would mean the old copy is not the
        # previous release (e.g. a frozen older copy), so the kept values would be stale.
        if reverts:
            print(f"{path} @ {shas[i][:7]}: {len(reverts)} kept values equal an earlier release's, e.g. {reverts[0]}")
        if len(reverts) >= 20 and len(reverts) > 0.1 * len(conflicts):
            raise SystemExit(f"{path}: {len(reverts)} of {len(conflicts)} doubled rows would revert to earlier values; check ECDC's files")
    print(f"{path} @ {shas[i][:7]}: {sum(map(len, groups.values()))} rows, {len(out)} unique, {len(conflicts)} revisions chosen")
    return out, base


def load(path, keyfn):
    return resolve(path, keyfn, releases(path))[0]


def week_info(yw):
    """Monday of an ISO week, its flu season (week 40 to week 39) and its week number within the season."""
    y, w = int(yw[:4]), int(yw[6:])
    start = datetime.date.fromisocalendar(y, w, 1)
    sy = y if w >= 40 else y - 1
    season = f"{sy}/{str(sy + 1)[2:]}"
    season_week = (start - datetime.date.fromisocalendar(sy, 40, 1)).days // 7 + 1
    return start.isoformat(), season, season_week


def main():
    pos = load("data/sentinelTestsDetectionsPositivity.csv", pos_key)
    rows = defaultdict(dict)
    for (country, yw, pathogen, ptype, sub, ind), v in pos.items():
        rows[(country, yw, pathogen, ptype, sub)][ind] = v
    out = []
    for (country, yw, pathogen, ptype, sub), v in rows.items():
        start, season, sw = week_info(yw)
        out.append([country, yw, start, season, sw, pathogen, ptype, sub, v.get("tests", ""), v.get("detections", ""), v.get("positivity", "")])
    out.sort(key=lambda r: (r[0] != "EU/EEA", r[0], r[1], r[5], r[6], r[7]))
    assert len(out) > 40000 and len({tuple(r[:2] + r[5:8]) for r in out}) == len(out)
    with open(ROOT / "data" / "sentinel-positivity.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["country", "week", "week_start", "season", "season_week", "pathogen", "type", "subtype", "tests", "detections", "positivity_pct"])
        w.writerows(out)

    ili = load("data/ILIARIRates.csv", ili_key)
    out2 = []
    for (country, yw, syndrome, age), v in ili.items():
        start, season, sw = week_info(yw)
        unit = {"Cyprus": "per 100 consultations", "Luxembourg": "per 100 consultations", "Malta": "per 100 consultations",
                "Finland": "per 100,000 consultations"}.get(country, "per 100,000 population")
        out2.append([country, yw, start, season, sw, syndrome, age, v, unit])
    out2.sort(key=lambda r: (r[0], r[1], r[5], r[6]))
    assert len(out2) > 30000
    with open(ROOT / "data" / "consultation-rates.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["country", "week", "week_start", "season", "season_week", "syndrome", "age", "rate", "unit"])
        w.writerows(out2)
    print(f"sentinel-positivity {len(out)} rows to {max(r[1] for r in out)}; consultation-rates {len(out2)} rows")


if __name__ == "__main__":
    main()
