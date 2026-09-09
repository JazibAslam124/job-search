"""Hard filter to drop listings that require German language proficiency
beyond what the candidate has (B1), keeping roles that are English-friendly
or don't state a high German bar.

Plain keyword matching, no LLM — runs alongside level_filter.py.
"""

from models import JobListing

# Phrases (German + English) that signal the role requires German fluency
# clearly beyond B1. Matched case-insensitively against title + description.
HIGH_GERMAN_REQUIRED = [
    "deutsch c1", "deutsch c2", "german c1", "german c2",
    "muttersprachlich", "muttersprachler", "native german", "native speaker german",
    "verhandlungssicheres deutsch", "verhandlungssicher in deutsch",
    "fließende deutschkenntnisse", "fließend deutsch", "fluent german",
    "sehr gute deutschkenntnisse", "exzellente deutschkenntnisse",
    "deutschkenntnisse zwingend erforderlich", "deutsch als muttersprache",
    "c1-niveau", "c2-niveau", "c1 level german", "c2 level german",
    # broader "good/solid German" phrasing, not just C1/C2/native
    "gute deutschkenntnisse", "gute deutsch-kenntnisse", "gutes deutsch",
    "good german skills", "good german knowledge", "good knowledge of german",
    "solid german skills", "solid german knowledge", "strong german skills",
    "very good german", "sehr gutes deutsch", "german proficiency required",
    "proficient in german", "german fluency required", "must speak german",
    "requires german", "german language skills required", "b2 deutsch",
    "german b2", "advanced german", "fortgeschrittene deutschkenntnisse",
]

# If any of these appear, treat the listing as explicitly English-friendly
# even if some German is mentioned elsewhere in the text (many Bavarian
# tech postings are English-first workplaces that still mention German
# only as "a plus").
ENGLISH_FRIENDLY_SIGNALS = [
    "english speaking", "english-speaking", "working language is english",
    "company language is english", "englisch als unternehmenssprache",
    "english required", "fluent english", "english is our company language",
    "team language is english",
]


def _contains_any(text: str, keywords: list[str]) -> bool:
    text = (text or "").lower()
    return any(kw in text for kw in keywords)


def filter_by_language(listings: list[JobListing], debug: bool = True) -> list[JobListing]:
    """Drop listings that explicitly require German beyond B1 level, unless
    the listing also signals it's an English-friendly workplace.
    """
    kept = []
    for job in listings:
        text = f"{job.title} {job.description}"

        requires_high_german = _contains_any(text, HIGH_GERMAN_REQUIRED)
        is_english_friendly = _contains_any(text, ENGLISH_FRIENDLY_SIGNALS)

        if requires_high_german and not is_english_friendly:
            if debug:
                print(f"[lang_filter] DROP (requires advanced German) '{job.title}'")
            continue

        kept.append(job)

    return kept
