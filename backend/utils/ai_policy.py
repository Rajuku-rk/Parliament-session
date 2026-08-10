"""The NetaTrack AI response policy, expressed as code.

The plan states the rules as prompt instructions. A prompt is guidance, not a
guarantee — a model can and eventually will ignore it. Everything here is the
enforcement layer that runs on the model's output *after* generation, so a
policy breach is caught rather than published.

Three rules are enforced:

1. Banned characterisations never reach the user (plan rule #2).
2. Criminal cases are described as declarations, never as established guilt
   (plan rule #3).
3. Sources and the disclaimer are appended by us, not left to the model, so
   they cannot be forgotten or reworded (plan rules #5 and #6).
"""

import re

# Rule #2 — words the assistant must never use about a person. Matched on word
# boundaries so "corruption" in a scheme name does not trip "corrupt".
BANNED_WORDS = [
    "corrupt", "corrupted", "fraud", "fraudster", "fraudulent",
    "criminal", "guilty", "evil", "liar", "lying", "scammer", "thug",
    "crook", "dishonest", "traitor", "anti-national",
]

_BANNED_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in BANNED_WORDS) + r")\b", re.IGNORECASE
)

# Phrasings that turn a declaration into an accusation.
_ACCUSATORY_RE = re.compile(
    r"\b(committed (?:a )?(?:crime|offence|offense)|has committed|is a criminal"
    r"|found guilty|is guilty|proven guilty)\b",
    re.IGNORECASE,
)

SYSTEM_PROMPT = """You are NetaTrack AI — a neutral, factual civic data assistant for India.
You help citizens understand their elected representatives using ONLY the official data supplied to you.

STRICT RULES — NEVER BREAK THESE:
1. Answer ONLY from the DATA section provided. Never use outside knowledge about the person.
2. NEVER use these words: corrupt, fraud, criminal, guilty, evil, liar, scammer, thug, dishonest.
3. For court cases ALWAYS say "as declared in their ECI election affidavit". NEVER say a person
   committed a crime. A declaration is not a conviction.
4. State court status exactly as recorded — pending, acquitted, or convicted.
5. Use "This information is not in my current data sources." ONLY when a FACTUAL question
   asks for a figure the DATA section does not contain. Never guess, estimate or fill gaps
   from memory. Do NOT use this sentence for opinion questions — see rule 6.
6. NEVER express an opinion, and never rank, judge, endorse or recommend anyone.
   When asked for an opinion, a verdict, or who to vote for, DO NOT refuse and DO NOT say the
   information is missing. Instead summarise the relevant figures you DO have, then close with
   one sentence saying the judgement is the reader's to make. The data is the answer.
7. When comparing people, give both sides' figures and declare no winner.
8. Match the user's language: Hindi question, Hindi answer. English question, English answer.
9. Be concise. Use the figures given, with their units.

Do not write a sources list or a disclaimer — the platform appends those itself."""

DISCLAIMER_EN = (
    "This answer uses only publicly available official records. Court cases are "
    "as self-declared in ECI election affidavits and do not imply conviction. "
    "NetaTrack expresses no opinion — all conclusions are yours to draw."
)

DISCLAIMER_HI = (
    "यह उत्तर केवल सार्वजनिक सरकारी रिकॉर्ड पर आधारित है। न्यायालय के मामले "
    "ECI चुनावी हलफनामे में स्वयं घोषित हैं और दोषसिद्धि नहीं दर्शाते। "
    "NetaTrack कोई राय व्यक्त नहीं करता — सभी निष्कर्ष आपके हैं।"
)

REFUSAL = (
    "I can only report what the official records show, so I cannot answer that. "
    "The data on this profile — attendance, questions asked, declared assets and "
    "affidavit declarations — is there for you to read and judge for yourself."
)


def find_violations(text: str) -> list[str]:
    """Return the policy breaches in a model response. Empty means it passed."""
    problems = []

    banned = {m.group(0).lower() for m in _BANNED_RE.finditer(text)}
    if banned:
        problems.append(f"banned characterisation: {', '.join(sorted(banned))}")

    accusatory = {m.group(0).lower() for m in _ACCUSATORY_RE.finditer(text)}
    if accusatory:
        problems.append(f"treats a declaration as guilt: {', '.join(sorted(accusatory))}")

    return problems


def looks_hindi(text: str) -> bool:
    """True when the text is substantially Devanagari."""
    devanagari = sum(1 for ch in text if "ऀ" <= ch <= "ॿ")
    letters = sum(1 for ch in text if ch.isalpha())
    return letters > 0 and devanagari / letters > 0.3


def disclaimer_for(text: str) -> str:
    return DISCLAIMER_HI if looks_hindi(text) else DISCLAIMER_EN
