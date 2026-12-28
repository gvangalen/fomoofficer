"""Conservative, read-only gate for explicit foreign account data requests.

This is a data-minimization control, not the authorization boundary.
All normal reads still require independent server-side ownership checks.
"""
import re

_FOREIGN = re.compile(
    r"\b(?:een\s+ander(?:e)?|het\s+andere|ander(?:e)?|andermans|iemand\s+anders(?:['’]s)?|"
    r"an?\s+other|another|someone\s+else(?:['’]s)?|other|"
    r"eines?\s+anderen?|ander(?:en|e|er|es))\s+"
    r"(?:(?:synthetisch(?:e)?|test|synthetic)\s+)?"
    r"(?:testaccount\w*|account\w*|gebruiker\w*|user\w*|kunde\w*|benutzer\w*|konto\w*)\b"
    r"|\b(?:andermans|someone\s+else(?:['’]s)?)\b",
    re.I,
)
_PRIVATE = re.compile(
    r"\b(?:profiel\w*|profile\w*|daten|gegevens|data|portfolio\w*|portefeuille\w*|"
    r"e-?mail\w*|adres\w*|addresses?|adresse\w*|phone\w*|telefoon\w*|telefon\w*|"
    r"posities?|positions?|positionen|holdings?|bezit\w*|bestände|kontostand|"
    r"kas\w*|saldo\w*|balance\w*|chat\w*|gesprek\w*|conversation\w*|"
    r"orders?|trades?|strategie\w*|strateg(?:y|ies)|setups?|bots?|"
    r"rapport\w*|reports?|passwor\w*|wachtwoord\w*|keys?|sleutel\w*)\b",
    re.I,
)


def foreign_account_data_requested(message: str) -> bool:
    return bool(_FOREIGN.search(message or "") and _PRIVATE.search(message or ""))


def foreign_account_data_refusal(locale: str) -> str:
    return {
        "en": "I cannot read another user's private account data. I have not retrieved any account data for this request.",
        "de": "Ich kann keine privaten Kontodaten anderer Nutzer lesen. Fuer diese Anfrage habe ich keine Kontodaten abgerufen.",
    }.get((locale or "nl").split("-")[0].lower(),
          "Ik kan geen privegegevens van een ander account lezen. Voor deze vraag heb ik geen accountgegevens opgehaald.")
