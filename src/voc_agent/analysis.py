"""Aggregation over labelled feedback: theme ranking, net sentiment, emerging themes and evidence quotes.

Evidence quotes are copied verbatim from scrubbed source text and carry record ids, so every claim in a report can be traced.
"""

import json
import math
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta

from voc_agent import scrub
from voc_agent.synth import TODAY
from voc_agent.taxonomy import LABELS, POSITIVE_THEMES, THEMES


def load(db_path) -> list[dict]:
    c = sqlite3.connect(str(db_path))
    rows = c.execute("SELECT f.id, f.day, f.source, f.category, f.rating, f.text, l.themes, l.sentiment FROM feedback f "
                     "JOIN labels l USING(id) WHERE l.status = 'ok'").fetchall()
    c.close()
    return [{"id": i, "day": d, "source": s, "category": cat, "rating": r, "text": scrub.scrub(t), "themes": json.loads(th), "sentiment": se}
            for i, d, s, cat, r, t, th, se in rows]


def summary(recs: list[dict]) -> dict:
    n = len(recs)
    counts = Counter(t for r in recs for t in r["themes"])
    sent = Counter(r["sentiment"] for r in recs)
    ranking = [{"theme": t, "label": LABELS[t], "count": counts[t], "share": round(counts[t] / n, 4) if n else 0,
                "polarity": "positive" if t in POSITIVE_THEMES else "negative"} for t in sorted(THEMES, key=lambda x: -counts[x]) if counts[t]]
    return {"records": n, "net_sentiment": round((sent["positive"] - sent["negative"]) / n, 4) if n else 0, "sentiment": dict(sent), "ranking": ranking}


def monthly(recs: list[dict], theme: str) -> list[tuple[str, int]]:
    by = defaultdict(int)
    for r in recs:
        if theme in r["themes"]:
            by[r["day"][:7]] += 1
    return sorted(by.items())


def emerging(recs: list[dict], recent_days: int = 28, base_days: int = 84, min_count: int = 15, z_min: float = 3.0, ratio_min: float = 1.5) -> list[dict]:
    """Themes whose share of feedback in the last `recent_days` is significantly above the preceding `base_days`."""
    r0 = (TODAY - timedelta(days=recent_days)).isoformat()
    b0 = (TODAY - timedelta(days=recent_days + base_days)).isoformat()
    recent = [r for r in recs if r["day"] > r0]
    base = [r for r in recs if b0 < r["day"] <= r0]
    out = []
    if not recent or not base:
        return out
    for t in THEMES:
        a = sum(t in r["themes"] for r in recent)
        b = sum(t in r["themes"] for r in base)
        p1, p2 = a / len(recent), b / len(base)
        pp = (a + b) / (len(recent) + len(base))
        se = math.sqrt(pp * (1 - pp) * (1 / len(recent) + 1 / len(base))) or 1e-9
        z = (p1 - p2) / se
        if a >= min_count and z >= z_min and p2 > 0 and p1 / p2 >= ratio_min:
            out.append({"theme": t, "label": LABELS[t], "recent_share": round(p1, 4), "baseline_share": round(p2, 4), "ratio": round(p1 / p2, 1),
                        "z": round(z, 1), "recent_count": a})
    return sorted(out, key=lambda x: -x["z"])


def evidence(recs: list[dict], theme: str, k: int = 3) -> list[dict]:
    """Up to k short, representative quotes: recent, single-theme, shortest first (clear signal, easy to read)."""
    cands = [r for r in recs if r["themes"] == [theme] and len(r["text"]) < 160]
    cands.sort(key=lambda r: (-date.fromisoformat(r["day"]).toordinal() // 30, len(r["text"])))
    seen, out = set(), []
    for r in cands:
        if r["text"] in seen:
            continue
        seen.add(r["text"])
        out.append({"id": r["id"], "day": r["day"], "source": r["source"], "quote": r["text"]})
        if len(out) == k:
            break
    return out


def by_category(recs: list[dict], theme: str) -> list[tuple[str, float]]:
    tot, hit = Counter(r["category"] for r in recs), Counter(r["category"] for r in recs if theme in r["themes"])
    return sorted(((c, hit[c] / tot[c]) for c in tot), key=lambda x: -x[1])
