"""User-selected inputs for an inert copy proposal. No owner lookup or write."""
import re

_REQUEST = re.compile(
    r"(?:(?:cfo|finn)[,:]?\s+)?(?:(?:kun|kan)\s+je\s+|can you |kannst du )?"
    r"(?:kopieer|kopiëren van|copy|duplicate|kopiere)\s+(?:mijn |my |mein |het )?"
    r"(?:handels|trading)?plan\s+(?P<source>.+?)\s+(?:naar|to|nach|voor|for|auf)\s+"
    r"(?P<destination>[A-Za-z0-9-]{2,10}(?:/[A-Za-z]{2,6})?)[?.!]?", re.I,
)


def copy_requested(text):
    return bool(_REQUEST.fullmatch(str(text or "").strip()))


def copy_slots(text, requested_slot=None):
    text = text.strip()
    match = _REQUEST.fullmatch(text)
    if match:
        name = match["source"].strip(" \"'“”")
        result = {"destination": match["destination"].upper()}
        if name and not re.search(r"\b(?:of|or|oder)\b", name, re.I):
            result["source_plan"] = name
        return result
    if requested_slot == "destination" and re.fullmatch(r"[a-zA-Z0-9-]{2,10}(?:/[A-Za-z]{2,6})?", text):
        return {"destination": text.upper()}
    if requested_slot == "source_plan" and re.fullmatch(r'#[1-9]\d{0,9}|"[^"]{1,80}"', text):
        return {"source_plan": text.strip('"')}
    return {}
