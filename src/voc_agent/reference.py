"""Offline stand-in for Claude: a keyword classifier. Deliberately incomplete, so it misses paraphrases the way a simple
baseline would. That is what lets the evals report honest, non-perfect scores. A real model should beat it on paraphrase."""

import json
import re

from voc_agent._kit.llm import Usage
from voc_agent.models import BatchLabels, ItemLabel

PATTERNS = {
    "sizing_runs_small": r"runs small|too tight|size up|snug|smaller than",
    "sizing_runs_large": r"runs large|too big|sized down|size down|baggy|swims on|huge",
    "fabric_quality": r"fabric|pilled|\bthin\b|stitching|shrunk|faded fast|unravel",
    "shipping_delay": r"arrived late|shipping|waiting on|delayed|weeks to arrive|transit|promised date|delivery",
    "color_mismatch": r"color|shade in|pictured|pictures|hue|brighter|darker",
    "return_process": r"return|refund|exchange|send it back",
    "service_praise": r"customer service|support|agent|\brep\b|service experience|staff|helpful|wonderful",
    "fit_love": r"fits perfectly|love the fit|comfortable|true to size|best fitting|perfect fit|feels great|spot on",
    "price_value": r"expensive|worth|pricey|value|fair price|overpriced|good deal",
    "website_issue": r"checkout|\bsite\b|app froze|promo code|website|cart|login|page errors",
    "damaged_item": r"damaged|stain|button was missing|hole in|\btear\b|wrong item|dirty|defective",
}
POSITIVE_PRICE = re.compile(r"great value|worth every|fair price|good deal")
POSITIVE = {"service_praise", "fit_love"}


def classify(text: str) -> ItemLabel | tuple[list[str], str]:
    t = text.lower()
    themes = [k for k, p in PATTERNS.items() if re.search(p, t)]
    pol = [(1 if (k in POSITIVE or (k == "price_value" and POSITIVE_PRICE.search(t))) else -1) for k in themes]
    sent = "neutral" if not pol or (min(pol) < 0 < max(pol)) else "positive" if pol[0] > 0 else "negative"
    return themes, sent


class ReferenceLLM:
    def structured(self, schema, system: str, user: str):
        items = json.loads(user)["items"]
        out = []
        for it in items:
            themes, sent = classify(it["text"])
            out.append(ItemLabel(id=it["id"], themes=themes, sentiment=sent))
        return BatchLabels(items=out), Usage(0, 0)  # offline: no tokens are spent
