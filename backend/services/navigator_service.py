"""Bounded browser navigation & evidence-grounded product/page comparison."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import quote_plus, urlparse

APPROVED_SITES: dict[str, dict[str, str]] = {
    "amazon.in": {
        "name": "Amazon India",
        "search_template": "https://www.amazon.in/s?k={query}",
        "budget_param": "&rh=p_36%3A-{paise}",
    },
    "amazon.com": {
        "name": "Amazon US",
        "search_template": "https://www.amazon.com/s?k={query}",
        "budget_param": "&rh=p_36%3A-{paise}",
    },
    "flipkart.com": {
        "name": "Flipkart",
        "search_template": "https://www.flipkart.com/search?q={query}",
        "budget_param": "&p%5B%5D=facets.price_range.from%3DMin&p%5B%5D=facets.price_range.to%3D{budget}",
    },
    "linkedin.com": {
        "name": "LinkedIn Jobs",
        "search_template": "https://www.linkedin.com/jobs/search/?keywords={query}",
        "budget_param": "",
    },
    "github.com": {
        "name": "GitHub",
        "search_template": "https://github.com/search?q={query}&type=repositories",
        "budget_param": "",
    },
    "scholar.google.com": {
        "name": "Google Scholar",
        "search_template": "https://scholar.google.com/scholar?q={query}",
        "budget_param": "",
    },
    "stackoverflow.com": {
        "name": "Stack Overflow",
        "search_template": "https://stackoverflow.com/search?q={query}",
        "budget_param": "",
    },
    "developer.mozilla.org": {
        "name": "MDN Web Docs",
        "search_template": "https://developer.mozilla.org/en-US/search?q={query}",
        "budget_param": "",
    },
    "docs.python.org": {
        "name": "Python Docs",
        "search_template": "https://docs.python.org/3/search.html?q={query}",
        "budget_param": "",
    },
    "wikipedia.org": {
        "name": "Wikipedia",
        "search_template": "https://en.wikipedia.org/w/index.php?search={query}",
        "budget_param": "",
    },
    "google.com": {
        "name": "Google Search",
        "search_template": "https://www.google.com/search?q={query}",
        "budget_param": "",
    },
}


@dataclass
class ParsedSearchIntent:
    site_domain: str
    site_name: str
    query: str
    max_budget: Optional[int]
    currency: str
    search_url: str
    approved: bool
    note: str = ""


def is_approved_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        host = (parsed.hostname or "").lower()
        return any(host == dom or host.endswith(f".{dom}") for dom in APPROVED_SITES)
    except Exception:
        return False


def parse_navigation_intent(
    user_query: str,
    site_hint: Optional[str] = None,
    budget_inr: Optional[int] = None,
) -> ParsedSearchIntent:
    """Parse English/Hindi/Hinglish navigation queries into bounded approved site URLs."""
    text = user_query.strip()
    lower = text.lower()

    # Determine site
    domain = "google.com"
    if site_hint:
        cleaned_hint = site_hint.lower().strip().replace("www.", "")
        for dom in APPROVED_SITES:
            if dom in cleaned_hint or cleaned_hint in dom:
                domain = dom
                break
    else:
        for kw, dom in [
            ("amazon.com", "amazon.com"),
            ("amazon", "amazon.in"),
            ("flipkart", "flipkart.com"),
            ("linkedin", "linkedin.com"),
            ("github", "github.com"),
            ("scholar", "scholar.google.com"),
            ("stackoverflow", "stackoverflow.com"),
            ("mdn", "developer.mozilla.org"),
            ("python docs", "docs.python.org"),
            ("wikipedia", "wikipedia.org"),
        ]:
            if kw in lower:
                domain = dom
                break

    # Extract INR / numeric budget if not explicitly supplied
    detected_budget = budget_inr
    currency = "USD" if domain == "amazon.com" else "INR"
    if detected_budget is None:
        m = re.search(
            r"(?:₹|rs\.?|inr|\$)?\s*(\d{2,6})\s*(?:ke\s+andar|under|below|tak|me|mein|max|budget)?",
            lower,
        )
        if m and any(
            marker in lower
            for marker in ("₹", "rs", "inr", "under", "below", "andar", "tak", "budget", "$")
        ):
            detected_budget = int(m.group(1))
        else:
            m2 = re.search(r"(?:under|below|less\s+than|max)\s*(?:₹|rs\.?|inr|\$)?\s*(\d{2,6})", lower)
            if m2:
                detected_budget = int(m2.group(1))

    # Clean product/search phrase from Hinglish/English filler and accidental site: operators
    cleaned_q = text
    site_op = re.search(r"\bsite:([a-z0-9.-]+)", lower)
    if site_op and not site_hint:
        op_dom = site_op.group(1).replace("www.", "")
        for dom in APPROVED_SITES:
            if dom in op_dom or op_dom in dom:
                domain = dom
                break

    filler_patterns = [
        r"\bsite:\S+",
        r"\b(amazon|flipkart|linkedin|github|google)\s*(?:\.(?:in|com))?\s*(par|pe|on|in)?\b",
        r"(?:₹|rs\.?|inr|\$)\s*\d{2,6}",
        r"\b\d{2,6}\s*(?:ke\s+andar|ke\s+niche|tak|rupaye|rupees)\b",
        r"\b(under|below|within|ke\s+andar|ke\s+niche|best|top|find\s+karo|search\s+karo|dhundo|dikhao|find|search|for|me|please|karo|batao)\b",
    ]
    for pat in filler_patterns:
        cleaned_q = re.sub(pat, " ", cleaned_q, flags=re.I)
    cleaned_q = re.sub(r"\s+", " ", cleaned_q).strip(" .,-?!")
    if not cleaned_q:
        cleaned_q = text

    spec = APPROVED_SITES[domain]
    url = spec["search_template"].format(query=quote_plus(cleaned_q))
    if detected_budget and spec["budget_param"]:
        if domain in ("amazon.in", "amazon.com"):
            url += spec["budget_param"].format(paise=detected_budget * 100)
        elif domain == "flipkart.com":
            url += spec["budget_param"].format(budget=detected_budget)

    return ParsedSearchIntent(
        site_domain=domain,
        site_name=spec["name"],
        query=cleaned_q,
        max_budget=detected_budget,
        currency=currency,
        search_url=url,
        approved=True,
        note=(
            f"Prepared approved {spec['name']} search for '{cleaned_q}'"
            + (f" within {currency} {detected_budget}" if detected_budget else "")
            + ". MILO will never bypass CAPTCHAs, invent prices, or place purchases."
        ),
    )


def build_grounded_comparison(
    captured_items: list[dict[str, Any]],
    max_budget: Optional[int] = None,
    source_url: str = "",
) -> dict[str, Any]:
    """Build comparison strictly from observed DOM items — never inventing missing fields."""
    cleaned_items: list[dict[str, Any]] = []
    for item in captured_items[:8]:
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        price_raw = str(item.get("price") or "").strip()
        rating_raw = str(item.get("rating") or "").strip()
        link = str(item.get("url") or source_url or "").strip()
        sponsored = bool(item.get("sponsored"))

        numeric_price: Optional[float] = None
        if price_raw:
            num_match = re.search(r"[\d,]+(?:\.\d+)?", price_raw)
            if num_match:
                try:
                    numeric_price = float(num_match.group(0).replace(",", ""))
                except ValueError:
                    numeric_price = None

        numeric_rating: Optional[float] = None
        if rating_raw:
            r_match = re.search(r"(\d(?:\.\d+)?)", rating_raw)
            if r_match:
                try:
                    numeric_rating = float(r_match.group(1))
                except ValueError:
                    numeric_rating = None

        within_budget: Optional[bool] = None
        if max_budget is not None and numeric_price is not None:
            within_budget = numeric_price <= max_budget

        cleaned_items.append(
            {
                "title": title[:140],
                "price": price_raw or "Not observed on page",
                "numeric_price": numeric_price,
                "rating": rating_raw or "Not observed on page",
                "numeric_rating": numeric_rating,
                "within_budget": within_budget,
                "sponsored": sponsored,
                "specs_status": "Specs not listed on search card",
                "url": link,
            }
        )

    # Deterministic grounded recommendation (works cleanly even when AI inference is unavailable)
    eligible = [it for it in cleaned_items if it["within_budget"] is not False and it["numeric_price"] is not None]
    pool = eligible or [it for it in cleaned_items if it["numeric_price"] is not None] or cleaned_items
    recommendation: Optional[dict[str, Any]] = None
    if pool:
        best = max(
            pool,
            key=lambda it: (
                1 if it["within_budget"] is True else 0,
                0 if it["sponsored"] else 1,
                it["numeric_rating"] or 0.0,
                -(it["numeric_price"] or 1e9),
            ),
        )
        caveats: list[str] = []
        if best["sponsored"]:
            caveats.append("Marked as Sponsored listing")
        if best["numeric_rating"] is None:
            caveats.append("Rating not shown on search card")
        if max_budget is not None and best["within_budget"] is False:
            caveats.append(f"Over target budget ({max_budget})")
        recommendation = {
            "title": best["title"],
            "price": best["price"],
            "rating": best["rating"],
            "sponsored": best["sponsored"],
            "url": best["url"],
            "reason": (
                f"Best observed {'within-budget ' if best['within_budget'] else ''}option at {best['price']}"
                + (f" ({best['rating']})" if best["numeric_rating"] is not None else " (rating unavailable)")
                + (f" — {'; '.join(caveats)}." if caveats else ".")
            ),
        }

    return {
        "observed_count": len(cleaned_items),
        "max_budget": max_budget,
        "source_url": source_url,
        "items": cleaned_items,
        "recommendation": recommendation,
        "disclaimer": "Prices, ratings, and sponsored flags are strictly from observed DOM cards (specs not listed unless opened).",
    }
