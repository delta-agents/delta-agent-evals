"""overstroomik.nl as a tool: how deep the water can get at an address in the Netherlands."""

import html
import re

import httpx
from pydantic import BaseModel


class OverstroomIk(BaseModel):
    address: str
    depth_in_m: float
    summary: str

    def __str__(self) -> str:
        return "\n".join(f"{key}: {value}" for key, value in self)


def overstroomik(address: str) -> OverstroomIk:
    """Get the maximum water depth at an address in the Netherlands, from overstroomik.nl."""
    # the site has no API: post the address as its search box does, then read the page it sends you to
    with httpx.Client(base_url="https://overstroomik.nl", follow_redirects=True, timeout=30) as site:
        site.get("/en")
        found = site.post("/en/location-situation", json={"searchString": address, "searchType": "search_field"})
        page = site.get(found.json()).text
    text = html.unescape(
        re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</\1>", "", page, flags=re.DOTALL)))
    )
    depth = re.search(r"(\d+[.,]\d+) meter ", text).group(1)
    summary = re.search(r"View water level (.+?) \1", text).group(1)
    return OverstroomIk(address=address, depth_in_m=float(depth.replace(",", ".")), summary=summary)
