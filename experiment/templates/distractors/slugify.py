"""URL slug construction with punctuation folding."""


SLUG_REPLACEMENTS = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}


def slugify(title):
    lowered = title.lower()
    for source, target in SLUG_REPLACEMENTS.items():
        lowered = lowered.replace(source, target)
    kept = [char if char.isalnum() else "-" for char in lowered]
    slug = "".join(kept).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug
