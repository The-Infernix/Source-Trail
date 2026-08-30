from __future__ import annotations

import re

from app.domain.claim import ClaimType, StructuredClaim
from app.services.claim_decomposition import decompose_claim
from app.services.input_service import NormalizedInput, clean_text

# Canonical name -> text aliases. Looked up case-insensitively. The first
# canonical name that matches becomes the claim's headline location.
LOCATIONS: dict[str, list[str]] = {
    "Turkey": ["turkey", "turkiye"],
    "Syria": ["syria"],
    "Oso": ["oso"],
    "Washington": ["washington"],
    "India": ["india"],
    "Vizag": ["vizag"],
    "Japan": ["japan"],
    "Brazil": ["brazil"],
    "United States": ["united states", "usa"],
    "China": ["china"],
    "Russia": ["russia"],
    "Venezuela": ["venezuela"],
    "Nepal": ["nepal"],
    "Lebanon": ["lebanon"],
    "Qatar": ["qatar"],
    "Pakistan": ["pakistan"],
    "Barcelona": ["barcelona", "camp nou"],
    "Palm Beach": ["mar-a-lago", "palm beach"],
    "Florida": ["florida"],
    "Washington, D.C.": ["washington d.c.", "d.c.", "district of columbia"],
}

EVENTS: dict[str, list[str]] = {
    "earthquake": ["earthquake"],
    "mudslide": ["mudslide", "landslide"],
    "flood": ["flood", "flooding"],
    "wildfire": ["wildfire", "forest fire"],
    "fire": ["fire"],
    "tsunami": ["tsunami"],
    "hurricane": ["hurricane", "typhoon", "cyclone"],
    "storm": ["storm"],
    "dam collapse": [
        "dam collapse",
        "dam break",
        "dam failure",
        "collapsed dam",
        "dam broke",
    ],
    "World Cup": ["world cup"],
    "inauguration": ["inauguration", "inaugural", "swearing-in", "sworn in"],
    "election discourse": [
        "election discourse",
        "presidential election",
        "election campaign",
        "election season",
    ],
    "breach shooting": [
        "breach shooting",
        "perimeter breach",
        "shooting",
        "shot and killed",
        "breach",
    ],
    "charity calendar photoshoot": ["charity calendar", "photoshoot", "photo shoot"],
}

CONCEPTS: dict[str, list[str]] = {
    "rescue dog": ["rescue dog", "rescue-dog", "hero dog"],
    "survivor": ["survivor"],
    "victim": ["victim"],
    "donation": ["donation", "donate"],
    "referee": ["referee", "referees"],
    "transgender": [
        "transgender",
        "trans woman",
        "trans man",
        "transgender person",
        "trans",
    ],
    "dam": ["dam", "dams"],
    "collapse": ["collapse", "collapsed", "collapsing"],
    "rain": ["rain", "rainfall"],
}

# Named people. Used for entities and for quote/identity claim-type inference.
PERSONS: dict[str, list[str]] = {
    "Hillary Clinton": ["hillary clinton"],
    "Donald Trump": ["donald trump"],
    "John F. Kennedy": ["john f. kennedy"],
    "Nelson Mandela": ["nelson mandela"],
    "Lionel Messi": ["lionel messi"],
    "Lamine Yamal": ["lamine yamal"],
    "Austin Tucker": ["austin tucker"],
}

# Other curated proper nouns (organizations, notable places).
PROPER_NOUNS: dict[str, list[str]] = {
    "UNICEF": ["unicef"],
    "FIFA": ["fifa"],
    "FC Barcelona": ["fc barcelona"],
    "Kishanganga": ["kishanganga"],
    "Guangxi": ["guangxi"],
}

US_PRESIDENTS = {
    "John F. Kennedy",
    "Donald Trump",
    "Joe Biden",
    "Barack Obama",
    "Bill Clinton",
    "George W. Bush",
    "George Washington",
}

QUANTITY_RE = re.compile(r"\b(\d+)\s+(lives|people|persons|victims)\b", re.IGNORECASE)
YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
ISO_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
MONTH_DAY_YEAR_RE = re.compile(
    r"\b([A-Z][a-z]+)\s+(\d{1,2}),?\s+((?:19|20)\d{2})\b"
)
MONTH_YEAR_RE = re.compile(r"\b([A-Z][a-z]+)\s+((?:19|20)\d{2})\b")
CAPITALIZED_RE = re.compile(r"[A-Z][a-zA-Z]{2,}")

MONTHS = {
    "january": "01", "february": "02", "march": "03", "april": "04",
    "may": "05", "june": "06", "july": "07", "august": "08",
    "september": "09", "october": "10", "november": "11", "december": "12",
}

STOPWORDS = {
    "the", "to", "of", "and", "in", "on", "for", "with", "a", "an",
    "is", "are", "was", "were", "at", "by", "this", "that", "from",
    "or", "as", "be", "his", "her", "she", "he", "it", "its", "who",
}

# Characters that end a sentence (so a following capital is not a proper noun).
_BOUNDARY_CHARS = set(".;:!?«»\"'\u201c\u201d\u2018\u2019\u2013\u2014-(")


def _word_match(alias: str, lowered: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", lowered) is not None


def _find_locations(text: str) -> tuple[list[str], list[str]]:
    """Return (canonical locations, matched names as written) found in the text."""
    lowered = text.lower()
    dc_present = "washington d.c." in lowered
    canonicals: list[str] = []
    as_written: list[str] = []
    for canonical, aliases in LOCATIONS.items():
        if canonical == "Washington" and dc_present:
            continue
        for alias in aliases:
            match = re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", lowered)
            if match:
                canonicals.append(canonical)
                as_written.append(text[match.start() : match.end()])
    return _dedupe(canonicals), _dedupe(as_written)


def _find_events(lowered: str) -> list[str]:
    events: list[str] = []
    for canonical, aliases in EVENTS.items():
        if any(_word_match(alias, lowered) for alias in aliases):
            events.append(canonical)

    if "dam" in lowered and "collaps" in lowered and "dam collapse" not in events:
        events.append("dam collapse")
    if ("breach" in lowered or ("shot" in lowered and "killed" in lowered)) and (
        "breach shooting" not in events
    ):
        events.append("breach shooting")
    if ("republican" in lowered or "democrat" in lowered) and (
        "election discourse" not in events
    ):
        events.append("election discourse")
    return events


def _find_concepts(lowered: str) -> list[str]:
    return [
        concept
        for concept, aliases in CONCEPTS.items()
        if any(_word_match(alias, lowered) for alias in aliases)
    ]


def _find_quantities(text: str) -> list[str]:
    return [match.group(0).lower() for match in QUANTITY_RE.finditer(text)]


def _find_persons(lowered: str) -> list[str]:
    return [
        name
        for name, aliases in PERSONS.items()
        if any(_word_match(alias, lowered) for alias in aliases)
    ]


def _find_proper_nouns(lowered: str) -> list[str]:
    return [
        name
        for name, aliases in PROPER_NOUNS.items()
        if any(_word_match(alias, lowered) for alias in aliases)
    ]


def _is_sentence_initial(text: str, start: int) -> bool:
    i = start - 1
    while i >= 0 and text[i].isspace():
        i -= 1
    return i < 0 or text[i] in _BOUNDARY_CHARS


def _find_generic_proper_nouns(text: str) -> list[str]:
    """Best-effort capitalized-name extraction for uncovered proper nouns.

    Conservative on purpose: skips sentence-initial capitals, acronyms and
    words that sit inside a longer capitalized phrase.
    """
    found: list[str] = []
    for match in CAPITALIZED_RE.finditer(text):
        token = match.group(0)
        if token.isupper() or token.lower() in STOPWORDS or len(token) < 3:
            continue
        if token.lower() in MONTHS:
            continue
        if _is_sentence_initial(text, match.start()):
            continue

        prev_char = text[match.start() - 1] if match.start() > 0 else ""
        next_char = text[match.end()] if match.end() < len(text) else ""
        if prev_char == "-" or next_char == "-":
            continue

        before = re.findall(r"\b\w+\b", text[: match.start()])
        after = re.findall(r"\b\w+\b", text[match.end() :])
        if before and before[-1][0].isupper():
            continue
        if after and after[0][0].isupper():
            continue
        found.append(token)
    return found


def _infer_claim_type(
    lowered: str,
    persons: list[str],
    concepts: list[str],
    events: list[str],
    locations: list[str],
) -> ClaimType:
    if any(c == "transgender" for c in concepts) or re.search(
        r"\b(discovered to be|is actually|identifies as|born a)\b", lowered
    ):
        return "identity_attribute"
    if _is_quoted_attribution(lowered, persons):
        return "quote_attribution"
    if events or locations:
        return "event_attribution"
    return "unclear"


def _is_quoted_attribution(lowered: str, persons: list[str]) -> bool:
    if not persons:
        return False
    quoted = any(char in lowered for char in "\"'«»\u201c\u2018")
    if not quoted:
        return False
    attributed = bool(re.search(r"[—\u2013-]\s*[a-z]", lowered))
    said = bool(re.search(r"\b(said|says|actually said|told)\b", lowered))
    return attributed or said


def _find_temporal(text: str, metadata: dict) -> str | None:
    iso = ISO_DATE_RE.search(text)
    if iso:
        return iso.group(1)
    mdy = MONTH_DAY_YEAR_RE.search(text)
    if mdy and mdy.group(1).lower() in MONTHS:
        return (
            f"{mdy.group(3)}-{MONTHS[mdy.group(1).lower()]}-"
            f"{int(mdy.group(2)):02d}"
        )
    my = MONTH_YEAR_RE.search(text)
    if my and my.group(1).lower() in MONTHS:
        return f"{my.group(2)}-{MONTHS[my.group(1).lower()]}"
    year = YEAR_RE.search(text)
    if year:
        return year.group(1)
    claimed = metadata.get("claimed_date")
    if claimed:
        return str(claimed)
    return None


def _dedupe(values: list[str]) -> list[str]:
    seen: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.append(value)
    return seen


def extract_claim(normalized: NormalizedInput) -> StructuredClaim:
    """Extract a StructuredClaim from a normalized input.

    Represents what the user is claiming. No truth assessment here.
    """
    text = clean_text(normalized.extracted_text or normalized.content)
    if not text:
        raise ValueError("no text available for claim extraction")
    lowered = text.lower()

    location_hits = _find_locations(text)
    locations = location_hits[0]
    events = _find_events(lowered)
    persons = _find_persons(lowered)

    location = locations[0] if locations else None
    if (
        location is None
        and "inauguration" in events
        and any(p in US_PRESIDENTS for p in persons)
    ):
        location = "Washington, D.C."

    concepts = _find_concepts(lowered)
    claim_type = _infer_claim_type(lowered, persons, concepts, events, locations)

    if claim_type == "quote_attribution" and not events:
        events.append("quote meme")

    entities = _dedupe(
        location_hits[0]
        + location_hits[1]
        + events
        + concepts
        + _find_quantities(text)
        + persons
        + _find_proper_nouns(lowered)
        + _find_generic_proper_nouns(text)
    )
    if any("camp nou" in entity.lower() for entity in entities) and "FC Barcelona" not in entities:
        entities.append("FC Barcelona")

    claim = StructuredClaim(
        claim=text,
        entities=entities,
        location=location,
        event=events[0] if events else None,
        temporal_reference=_find_temporal(text, normalized.metadata),
        claim_type=claim_type,
    )
    claim.components = decompose_claim(claim, normalized.type)
    return claim
