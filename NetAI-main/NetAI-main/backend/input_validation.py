"""Intake-time validation. Runs in /backend *before* the rule engine and the
AI never see unvalidated input. Each field gets a list of hard errors (block)
and soft warnings (shown, but advance the conversation) per field.

Heuristics stay deliberately simple — the point is to stop empty, mashed, or
off-flow input, not to be a grammar police. NETWORK engineer idioms (IPs,
interface names) must never trip these.
"""
import re

MIN_CHARS = 15
MIN_WORDS = 3
MAX_CONSECUTIVE_CONSONANTS = 5

VOWELS = frozenset("aeiou")
SCREEN_PROMPT = r"^[rs\d>#\s.:/-]{1,6}$"
CISCO_KEYWORDS = ("show", "sh ip", "interface", "route", "vlan", "switchport",
                  "arp", "ping", "config", "running-config", "access-list", "ip route")
IP_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")

OFF_FLOW_RE = re.compile(r"\b(fix|solve|diagnos|show me|what should|how (do|can|to)|can you|please|just)\b|\?\s*$")


def _clean(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


def _word_like(word: str) -> bool:
    w = _clean(word)
    if len(w) < 3 or any(c.isdigit() for c in w):
        return False
    if not any(c in VOWELS for c in w):
        return False
    run = 0
    for c in w:
        if c in VOWELS:
            run = 0
        else:
            run += 1
            if run > MAX_CONSECUTIVE_CONSONANTS:
                return False
    return True


def _mashy(text: str) -> bool:
    """True when the text contains real tokens, but none of them word-shaped
    (e.g. 'kljs[gksJgjpja')."""
    tokens = [w for w in text.lower().split() if len(w) >= 3]
    return bool(tokens) and not any(_word_like(w) for w in tokens)


def _is_screen_prompt(text: str) -> bool:
    return bool(re.fullmatch(SCREEN_PROMPT, text.strip()))


def validate_text(text: str, label: str) -> list[str]:
    """Hard errors for a free-text evidence field."""
    text = (text or "").strip()
    if _is_screen_prompt(text):
        return [f"That looks like a screen prompt, not a {label} — describe what you see in plain words."]
    if len(text) < MIN_CHARS:
        return [f"That {label} is too short to work with — give me at least {MIN_CHARS} characters."]
    if len(text.split()) < MIN_WORDS:
        return [f"That {label} needs more than {MIN_WORDS} words — describe it in a full sentence."]
    if not any(c in VOWELS for c in text.lower()):
        return [f"That {label} has no vowels, so it reads like a keyboard-mash — try plain words."]
    if _mashy(text):
        return [f"That {label} doesn't look like real words — try describing it plainly (e.g. \"PC can't reach the server\")."]
    return []


def cli_warnings(text: str) -> list[str]:
    """Soft warnings for show_outputs: it should loosely resemble terminal output."""
    text = (text or "").strip()
    if not text or ":" in text or any(k in text.lower() for k in CISCO_KEYWORDS) or IP_RE.search(text):
        return []
    return ["That doesn't quite look like show-command output (no colons, Cisco keywords, or IPs) — but I've kept it."]


def is_off_flow(text: str) -> bool:
    """True when the user is asking the chat to act like a chatbot instead of
    supplying evidence (e.g. 'just fix it for me')."""
    return bool(OFF_FLOW_RE.search((text or "").strip()))


def validate_field(field: str, value: str) -> dict:
    """Return {errors, warnings} for one intake field.

    field in {'symptom', 'topology_note', 'show_outputs'}
    """
    if field == "show_outputs":
        return {"errors": validate_text(value, "show output"), "warnings": cli_warnings(value)}
    label = "symptom description" if field == "symptom" else "topology description"
    return {"errors": validate_text(value, label), "warnings": []}