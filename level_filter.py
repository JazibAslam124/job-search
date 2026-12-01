"""Step 5.5 of the pipeline: hard filter listings down to intern /
working-student level roles that are either located in Bavaria (onsite or
remote) or genuinely remote anywhere in Germany — before spending LLM calls
ranking anything off-target.

Plain keyword matching, no LLM. This runs on both sources uniformly, since
JSearch's employment_types filter and Adzuna's API don't reliably agree on
what counts as "internship" across postings.
"""

import re

from models import JobListing

# Titles containing any of these are almost never intern/working-student roles.
SENIORITY_EXCLUDE = [
    "senior", "sr.", " sr ", "lead ", "principal", "staff ", "head of",
    "director", "manager", "chef ", "architect", "vp ", "vice president",
    "expert ", "specialist ",
]

# Require at least one of these in the title OR description to count as
# intern/working-student level.
LEVEL_INCLUDE = [
    "intern", "internship", "praktik", "werkstudent", "working student",
    "trainee", "duales studium", "dual student", "student assistant",
    "hiwi", "co-op", "coop",
]

# Matched as substrings against the listing's location string.
BAVARIA_KEYWORDS = [
    "bavaria", "bayern", "oberbayern", "niederbayern", "oberpfalz",
    "oberfranken", "mittelfranken", "unterfranken",
    "munich", "münchen", "muenchen", "nuremberg", "nürnberg", "nuernberg",
    "augsburg", "regensburg", "würzburg", "wuerzburg", "wurzburg",
    "ingolstadt", "fürth", "fuerth", "furth", "erlangen", "bamberg",
    "bayreuth", "passau", "deggendorf", "landshut", "aschaffenburg",
    "rosenheim", "kempten", "schweinfurt", "amberg", "straubing", "weiden",
    "freising", "dachau", "fürstenfeldbruck", "garching", "ismaning",
    "unterschleißheim", "unterschleissheim", "unterföhring", "martinsried",
    "planegg", "germering", "starnberg", "neu-ulm", "memmingen", "coburg",
    "kaufbeuren", "ansbach", "burghausen", "traunstein", "ebersberg", "erding",
]

# Too short to match as a substring ("Hofheim", "Bahnhof" are not Bavarian),
# so these are matched as whole words only.
BAVARIA_WHOLE_WORD = ["hof"]

# A location string that itself says remote (JSearch sets "Remote (...)").
REMOTE_LOCATION_KEYWORDS = ["remote", "home office", "homeoffice", "home-office"]

# Phrases in the posting text that mean the job can be done fully remotely.
# Plain "Homeoffice" is deliberately NOT here: in German postings it usually
# means a hybrid perk for an onsite job.
REMOTE_TEXT_KEYWORDS = [
    "remote", "work from home", "wfh", "ortsunabhängig", "ortsunabhaengig",
]

# If the text also contains one of these, "remote" most likely means hybrid.
HYBRID_MARKERS = [
    "hybrid", "teilweise remote", "teils remote", "partly remote",
    "partially remote", "part remote",
]


def _contains_any(text: str, keywords: list[str]) -> bool:
    text = (text or "").lower()
    return any(kw in text for kw in keywords)


def _is_bavarian(location: str) -> bool:
    loc = (location or "").lower()
    if any(kw in loc for kw in BAVARIA_KEYWORDS):
        return True
    return any(re.search(rf"\b{re.escape(w)}\b", loc) for w in BAVARIA_WHOLE_WORD)


def classify_location(job: JobListing) -> str:
    """Return 'bavaria', 'remote' or 'other' for a listing."""
    if _is_bavarian(job.location):
        return "bavaria"

    if _contains_any(job.location, REMOTE_LOCATION_KEYWORDS):
        return "remote"

    text = f"{job.title} {job.description}"
    if _contains_any(text, REMOTE_TEXT_KEYWORDS) and not _contains_any(text, HYBRID_MARKERS):
        return "remote"

    return "other"


def filter_listings(listings: list[JobListing], debug: bool = True) -> list[JobListing]:
    """Keep only intern/working-student listings that are in Bavaria
    (onsite or remote) or remote anywhere in Germany.

    debug=True prints the reason each dropped listing was excluded.
    """
    kept = []
    for job in listings:
        title = job.title or ""
        desc = job.description or ""
        loc = job.location or ""

        if _contains_any(title, SENIORITY_EXCLUDE):
            if debug:
                print(f"[filter] DROP (seniority) '{title}' | loc='{loc}'")
            continue

        if not (_contains_any(title, LEVEL_INCLUDE) or _contains_any(desc, LEVEL_INCLUDE)):
            if debug:
                print(f"[filter] DROP (not intern/wstudent) '{title}' | loc='{loc}'")
            continue

        if classify_location(job) == "other":
            if debug:
                print(f"[filter] DROP (location) '{title}' | loc='{loc}'")
            continue

        kept.append(job)

    return kept
