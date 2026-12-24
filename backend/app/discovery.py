"""Local text retrieval and a finite decision tree. No client training data."""

import re
from collections import Counter
from math import log, sqrt

# Profile vocabulary, decision, choices, positive follow-ups, example product
profiles = {
    "Bakery": (
        "baker cakes cake bread pastry pastries cupcakes dessert orders bake shop",
        "Do you accept custom cake orders?",
        "Which flavours are available?|Which cake sizes can customers order?|Can customers add a personal message?|Can customers provide a reference image?|How far ahead must they book?",
        "Celebration cakes",
    ),
    "Restaurant": (
        "dining menu food chef reservations tables cafe takeaway",
        "Can guests book tables?",
        "How should guests choose a time?|What is the largest party you accept?|How do you confirm the booking?",
        "Seasonal menu",
    ),
    "Fashion": (
        "clothing apparel garment clothes boutique collection dresses accessories",
        "Do you sell items in multiple sizes?",
        "How should shoppers choose their size?|Which items need a fit guide?|How should exchanges work?",
        "The new collection",
    ),
    "Education": (
        "courses school teacher training classes college academy learners",
        "Can students apply online?",
        "Which courses accept applications?|Which documents are required?|When do applications close?",
        "Featured courses",
    ),
    "Real estate": (
        "property properties realtor apartments listings homes rent housing",
        "Can visitors arrange viewings?",
        "How should they choose a time?|Which agent receives requests?|Are virtual tours available?",
        "Available homes",
    ),
    "Photography": (
        "photographer photo portraits pictures wedding galleries portfolio",
        "Will clients need private galleries?",
        "How should access be granted?|Can clients download images?|When should access expire?",
        "Selected portraits",
    ),
    "Architecture": (
        "architect architects buildings interiors construction floor plans",
        "Should projects include floor plans?",
        "Which projects have publishable plans?|Who approves publication?|Should plans be downloadable?",
        "Built spaces",
    ),
    "Healthcare": (
        "clinic physician hospital practice dentist dental doctor medical",
        "Can visitors request appointments?",
        "Which services accept bookings?|Which contact channel is approved?|How will availability be shown?",
        "Our services",
    ),
    "Salon": (
        "hair beauty stylist spa manicure haircut nails",
        "Do customers book treatments online?",
        "Can customers pick a stylist?|How long is each service?|How much notice is needed to cancel?",
        "Signature treatments",
    ),
    "General business": (
        "business services store shop company consulting",
        "Should visitors request a quote?",
        "What should a quote request contain?|Who follows up?|When should visitors expect an answer?",
        "What we do",
    ),
}
styles = {
    "Editorial": "premium refined luxury elegant photography serif spacious gallery editorial",
    "Catalogue": "shop store ordering products prices menu compact catalogue cards filters",
    "Studio": "simple minimalist bold modern contact book booking appointment service inquiry studio",
}


def scores(text, docs):
    def tokens(s):
        return Counter(re.findall(r"[a-z0-9]+", s.lower()))

    corpus = {k: tokens(k + " " + v) for k, v in docs.items()}

    def vector(words):
        return {
            w: n
            * (1 + log((len(corpus) + 1) / (1 + sum(w in d for d in corpus.values()))))
            for w, n in words.items()
        }

    def norm(v):
        return sqrt(sum(n * n for n in v.values())) or 1

    query = vector(tokens(text))

    def cosine(v):
        return sum(query.get(w, 0) * n for w, n in v.items()) / (norm(v) * norm(query))

    return {k: cosine(vector(d)) for k, d in corpus.items()}


def classify(text):
    matches = scores(text, {k: v[0] for k, v in profiles.items()})
    best = max(matches, key=matches.get)
    return (
        best
        if matches[best] and list(matches.values()).count(matches[best]) == 1
        else "General business"
    )


def questionnaire(industry, text):
    _, gate, follow, product = profiles[industry]
    questions = []

    def add(key, label, choices="", condition=""):
        questions.append(
            {
                "id": key,
                "label": label,
                "options": choices.split("|") if choices else [],
                "when": condition,
            }
        )

    if not re.search(
        r"\b(?:main goal|objective|purpose) (?:is|:)", text, re.IGNORECASE
    ):
        add(
            "goal",
            "What should visitors do first?",
            "Explore services|Place an order|Book a visit|Get in touch",
        )
    if not re.search(
        r"target (?:audience|customers)|our customers are", text, re.IGNORECASE
    ):
        add("audience", "Who are your main customers?")
    add("offer", "What should we feature first?")
    add(
        "branding",
        "What visual direction suits your brand?",
        "Editorial|Catalogue|Studio|Use our existing brand",
    )
    known = industry == "Bakery" and re.search(
        r"\b(?:we (?:offer|accept|make)|we (?:do not|don't) (?:offer|accept|make)) custom cake",
        text,
        re.IGNORECASE,
    )
    if not known:
        add("gate", gate, "Yes|No")
    if not known or not re.search(r"do not|don't", known.group(), re.IGNORECASE):
        for i, q in enumerate(follow.split("|")):
            if i == 4 and re.search(
                r"\d+ (hours?|days?) (?:notice|in advance)", text, re.IGNORECASE
            ):
                continue
            add(
                "detail" + str(i),
                q,
                "Yes|No" if q.startswith(("Can ", "Should ", "Are ")) else "",
                "" if known else "gate",
            )
    if not re.search(r"\bbudget.{0,24}\d|[$₹€£]\s*\d", text, re.IGNORECASE):
        add("budget", "What budget range should we work within?")
    if not re.search(r"(deadline|launch|due|deliver).{0,28}\d", text, re.IGNORECASE):
        add("timeline", "When do you need to launch?")
    add(
        "content",
        "Who will supply the text and photographs?",
        "Our team|Freelancer|Shared",
    )
    add("success", "What must work before you sign off?")
    return {
        "questions": questions,
        "styles": sorted(styles, key=scores(text, styles).get, reverse=True),
        "product": product,
    }


def follow_up(form, history, extra):
    """Suppress settled questions without exposing the previous answers."""
    settled = {}
    for chat in history:
        for turn in chat["turns"]:
            answer = turn["answer"].strip().casefold()
            if answer not in {"skip", "not sure"}:
                settled[turn["question"].strip().casefold()] = answer
    gate = next((q["label"] for q in form["questions"] if q["id"] == "gate"), "")
    decision = settled.get(gate.casefold())
    pending = []
    for q in form["questions"]:
        if q["label"].casefold() in settled:
            continue
        if q["when"] and decision:
            if decision != "yes":
                continue
            q["when"] = ""
        pending.append(q)
    seen = set(settled) | {q["label"].casefold() for q in pending}
    for i, label in enumerate(extra):
        key = label.strip().casefold()
        if key and key not in seen:
            pending.append(
                {"id": f"custom{i}", "label": label.strip(), "options": [], "when": ""}
            )
            seen.add(key)
    form["questions"] = pending
