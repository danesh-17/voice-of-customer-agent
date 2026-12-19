from typing import Literal

from pydantic import BaseModel

from voc_agent.taxonomy import THEMES

Theme = Literal[tuple(THEMES)]  # type: ignore[valid-type]
Sentiment = Literal["positive", "neutral", "negative"]


class ItemLabel(BaseModel):
    id: int
    themes: list[Theme]
    sentiment: Sentiment


class BatchLabels(BaseModel):
    items: list[ItemLabel]
