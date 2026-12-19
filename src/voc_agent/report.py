"""Self-contained HTML report: theme ranking, emerging issues, trends and traceable evidence quotes."""

import html
from pathlib import Path

from voc_agent import analysis
from voc_agent.synth import TODAY
from voc_agent.taxonomy import POSITIVE_THEMES


def _spark(points: list[tuple[str, int]], color: str, w=220, h=48) -> str:
    if len(points) < 2:
        return ""
    vals = [v for _, v in points]
    hi = max(vals) or 1
    xs = [i * (w - 8) / (len(points) - 1) + 4 for i in range(len(points))]
    ys = [h - 6 - v / hi * (h - 12) for v in vals]
    d = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(zip(xs, ys, strict=True)))
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="trend"><path d="{d}" fill="none" stroke="{color}" '
            f'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="3.5" fill="{color}"/></svg>')


def build(db_path, out: Path) -> Path:
    recs = analysis.load(db_path)
    s = analysis.summary(recs)
    em = analysis.emerging(recs)
    top = s["ranking"][:6]
    mx = max((r["count"] for r in top), default=1)
    bars = ""
    for r in s["ranking"]:
        pos = r["theme"] in POSITIVE_THEMES
        col = "#2ec4b6" if pos else "#f72585"
        bars += (f'<div class="row"><span class="nm">{html.escape(r["label"])}</span><span class="bar"><i style="width:{r["count"] / mx * 100:.0f}%;'
                 f'background:{col}"></i></span><span class="ct">{r["count"]:,} <small>({r["share"] * 100:.1f}%)</small></span></div>')
    emhtml = "".join(f'<div class="alert"><b>🚨 {html.escape(e["label"])}</b> is {e["ratio"]}x its usual share of feedback: '
                     f'{e["recent_share"] * 100:.1f}% over the last 4 weeks vs {e["baseline_share"] * 100:.1f}% before (z={e["z"]}, n={e["recent_count"]}).</div>'
                     for e in em) or '<div class="ok">No emerging issues detected.</div>'
    cards = ""
    for r in top:
        ev = "".join(f'<blockquote>“{html.escape(q["quote"])}”<small> record {q["id"]} · {q["source"]} · {q["day"]}</small></blockquote>' for q in analysis.evidence(recs, r["theme"]))
        col = "#2ec4b6" if r["theme"] in POSITIVE_THEMES else "#f72585"
        cat = analysis.by_category(recs, r["theme"])[0]
        cards += (f'<div class="card"><div class="ch"><h3>{html.escape(r["label"])}</h3>{_spark(analysis.monthly(recs, r["theme"]), col)}</div>'
                  f'<p class="meta">{r["count"]:,} mentions · most common in <b>{cat[0]}</b> ({cat[1] * 100:.0f}% of that category)</p>{ev}</div>')
    pos = s["sentiment"].get("positive", 0)
    neg = s["sentiment"].get("negative", 0)
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Voice of customer (synthetic data)</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
body{{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;margin:0;background:#effaf6;color:#0f172a}}
header{{background:linear-gradient(120deg,#06d6a0,#1b9aaa,#118ab2);color:#fff;padding:28px 36px}} header h1{{margin:0}} header p{{margin:6px 0 0;opacity:.92}}
main{{max-width:1050px;margin:0 auto;padding:22px}} .tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}}
.tile{{background:#fff;border-radius:16px;padding:16px;box-shadow:0 2px 10px rgba(17,138,178,.14)}} .tile .v{{font-size:28px;font-weight:800}} .tile .l{{color:#64748b;font-size:13px}}
.box{{background:#fff;border-radius:16px;padding:18px;margin-top:18px;box-shadow:0 2px 10px rgba(17,138,178,.14)}} h2{{font-size:16px;margin:0 0 12px}}
.row{{display:flex;align-items:center;gap:10px;margin:7px 0;font-size:14px}} .nm{{width:190px}} .bar{{flex:1;background:#eef2f7;border-radius:8px;height:14px;overflow:hidden}} .bar i{{display:block;height:100%;border-radius:8px}} .ct{{width:120px;text-align:right}}
.alert{{background:#fff0f6;border-left:5px solid #f72585;padding:10px 14px;border-radius:8px;margin:8px 0}} .ok{{background:#e6fcf5;border-left:5px solid #06d6a0;padding:10px 14px;border-radius:8px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:16px;margin-top:18px}} .card{{background:#fff;border-radius:16px;padding:16px;box-shadow:0 2px 10px rgba(17,138,178,.14)}}
.ch{{display:flex;justify-content:space-between;align-items:center}} h3{{margin:0;font-size:16px}} .meta{{color:#64748b;font-size:13px}}
blockquote{{margin:8px 0;padding:8px 12px;background:#f1f5f9;border-radius:10px;font-size:14px}} blockquote small{{display:block;color:#94a3b8;font-size:11px;margin-top:3px}}
footer{{text-align:center;color:#64748b;font-size:12px;padding:22px}}</style></head><body>
<header><h1>Voice of customer</h1><p>{s["records"]:,} feedback items · as of {TODAY.isoformat()} · SYNTHETIC DATA for a fictional brand · PII scrubbed before analysis</p></header><main>
<div class="tiles"><div class="tile"><div class="l">Feedback analyzed</div><div class="v">{s["records"]:,}</div></div>
<div class="tile"><div class="l">Net sentiment</div><div class="v">{s["net_sentiment"] * 100:+.0f}</div></div>
<div class="tile"><div class="l">Positive / Negative</div><div class="v">{pos:,} / {neg:,}</div></div>
<div class="tile"><div class="l">Emerging issues</div><div class="v">{len(em)}</div></div></div>
<div class="box"><h2>🚨 Emerging issues (last 4 weeks vs the 12 weeks before)</h2>{emhtml}</div>
<div class="box"><h2>📊 Themes, ranked by mentions</h2>{bars}</div>
<div class="cards">{cards}</div></main>
<footer>Quotes are verbatim from scrubbed source text and carry record ids for traceability.</footer></body></html>"""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)
    return out
