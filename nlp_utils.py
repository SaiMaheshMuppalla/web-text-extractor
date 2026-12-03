from collections import Counter, defaultdict

import spacy

nlp = spacy.load("en_core_web_sm")

MAX_CHARS = 50_000
SKIP_LABELS = {"CARDINAL", "ORDINAL"}

LABEL_DESCRIPTIONS = {
    "PERSON": "People", "ORG": "Organizations", "GPE": "Countries / Cities",
    "LOC": "Locations", "DATE": "Dates", "TIME": "Times", "MONEY": "Money",
    "PERCENT": "Percentages", "NORP": "Groups / Nationalities",
    "FAC": "Facilities", "PRODUCT": "Products", "EVENT": "Events",
    "WORK_OF_ART": "Works of Art", "LAW": "Laws", "LANGUAGE": "Languages",
    "QUANTITY": "Quantities",
}


def analyze(text: str) -> dict:
    text = text[:MAX_CHARS]
    doc = nlp(text)

    # ---- Entities, grouped by type, with frequency ----
    grouped = defaultdict(Counter)
    for ent in doc.ents:
        if ent.label_ in SKIP_LABELS:
            continue
        name = " ".join(ent.text.split())
        grouped[ent.label_][name] += 1

    entities = [
        {
            "label": label,
            "description": LABEL_DESCRIPTIONS.get(label, label),
            "items": [{"text": t, "count": c} for t, c in counter.most_common(15)],
            "total": sum(counter.values()),
        }
        for label, counter in grouped.items()
    ]
    entities.sort(key=lambda g: g["total"], reverse=True)

    # ---- Keywords (lemmas of meaningful words) ----
    words = [
        t.lemma_.lower()
        for t in doc
        if t.pos_ in ("NOUN", "PROPN", "ADJ")
        and t.is_alpha
        and not t.is_stop
        and len(t.text) > 2
    ]
    freq = Counter(words)
    keywords = [{"text": w, "count": c} for w, c in freq.most_common(15)]

    # ---- Extractive summary: score sentences by keyword frequency ----
    sentences = [s for s in doc.sents if 6 <= len(s.text.split()) <= 60]
    scored = []
    for i, s in enumerate(sentences):
        tokens = [t.lemma_.lower() for t in s if t.is_alpha and not t.is_stop]
        if not tokens:
            continue
        score = sum(freq.get(t, 0) for t in tokens) / len(tokens)
        scored.append((score, i, s.text.strip()))
    top = sorted(scored, reverse=True)[:3]
    summary = [s for _, _, s in sorted(top, key=lambda x: x[1])]  # original order

    # ---- Stats ----
    word_count = sum(1 for t in doc if t.is_alpha)
    stats = {
        "words": word_count,
        "sentences": len(list(doc.sents)),
        "reading_time_min": max(1, round(word_count / 200)),
        "unique_entities": sum(len(g["items"]) for g in entities),
    }

    return {
        "entities": entities,
        "keywords": keywords,
        "summary": summary,
        "stats": stats,
    }