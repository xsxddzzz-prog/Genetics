"""
================================================================================
MISTER MOHAMED SHABAN'S BIOETHICS & GENETIC DETECTIVE LAB
================================================================================
A Flask-based interactive educational web application that teaches:
  1. Autosomal-dominant inheritance (Huntington's Disease pedigree analysis)
  2. Bioethical reasoning (PGD vs. medical transparency dilemma)
  3. AI-assisted ethical feedback (local NLP evaluation engine)

Architect, Designer & Sole Author: Mister Mohamed Shaban
(Mr. Mohamed Shaban El-Sayed El-Sheshtawy)

Run:
    pip install flask
    python app.py
    # Then open http://127.0.0.1:5000 in any browser
================================================================================
"""

from flask import Flask, render_template, request, jsonify
import re
import unicodedata

# -----------------------------------------------------------------------------
# Flask Application Bootstrapping
# -----------------------------------------------------------------------------
app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["JSON_SORT_KEYS"] = False  # Preserve insertion order for readability

# =============================================================================
# STAGE 1 — PEDIGREE ANSWER KEY & VALIDATION
# =============================================================================
# The canonical genotypes for the Willow Creek family.
# Huntington's Disease is autosomal dominant; affected individuals are
# heterozygous (Hh) since homozygous (HH) is extremely rare and juvenile-lethal.
# The husband is untested -> his genotype is genuinely unknown.
# -----------------------------------------------------------------------------
CANONICAL_GENOTYPES = {
    "gf":   "Hh",   # Paternal Grandfather  — AFFECTED
    "gm":   "hh",   # Paternal Grandmother  — UNAFFECTED
    "dad":  "Hh",   # Husband's Father      — AFFECTED
    "mom":  "hh",   # Husband's Mother      — UNAFFECTED
    "wife": "hh",   # Wife                  — UNAFFECTED (no family history)
}
# The husband is untested, so the only correct answer acknowledges uncertainty
# ("Hh or hh" — he has a 50% risk of carrying the mutant allele).
HUSBAND_EXPECTED = "Hh or hh"


def _normalize(text: str) -> str:
    """Lowercase, unicode-normalize, collapse whitespace. Used for free text."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text.strip())
    text = re.sub(r"\s+", " ", text)
    return text.lower()


def _normalize_genotype(text: str) -> str:
    """
    Normalize a genotype token ('HH', 'Hh', 'hh').

    The convention is: uppercase H = dominant (mutant) allele,
    lowercase h = recessive (normal) allele. Lowercasing naively would
    collapse 'HH', 'Hh', 'hh' all to 'hh', which destroys information.
    Instead we preserve the case of each character and sort so that
    uppercase 'H' always precedes lowercase 'h' (canonical form 'Hh').
    """
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text.strip())
    # Strip surrounding whitespace/punctuation
    text = text.strip().strip(",.;:!?")
    if len(text) < 2:
        return ""
    # Take the first two alphabetic 'h' characters (case-preserving)
    chars = []
    for c in text:
        if c.lower() == "h" and len(chars) < 2:
            chars.append(c)  # preserve original case
    if len(chars) != 2:
        return ""
    # Sort: uppercase ('H') first, then lowercase ('h')
    chars.sort(key=lambda c: (c.islower(), c))
    return "".join(chars)


def _normalize_husband(text: str) -> str:
    """
    Normalize the husband's 'uncertainty' answer.

    Accepts variants such as:
      'Hh or hh', 'hh or Hh', 'Hh/hh', 'Hh,hh', 'Hh OR HH' (rejected)
    Returns a canonical token like 'Hh+hh' if both Hh and hh are present,
    otherwise the single normalized genotype.
    """
    if not text:
        return ""
    # Find all genotype-like tokens (two H/h chars, case-mixed)
    tokens = re.findall(r"[Hh]{2}", text)
    if not tokens:
        return ""
    normalized = {_normalize_genotype(t) for t in tokens}
    # Build a sorted, unique representation
    return "+".join(sorted(normalized))


def validate_pedigree(payload: dict) -> dict:
    """
    Validate the student's genotype entries against the canonical key.

    Returns:
      - all_correct (bool)
      - fields: per-field correctness + submitted/expected
      - message: teaching message
    """
    any_wrong = False
    results = {}

    # --- Standard genotype fields (gf, gm, dad, mom, wife) ---
    for f in ["gf", "gm", "dad", "mom", "wife"]:
        raw = payload.get(f, "") or ""
        norm = _normalize_genotype(raw)
        expected = CANONICAL_GENOTYPES[f]
        ok = (norm == expected)
        results[f] = {
            "submitted": raw,
            "normalized": norm,
            "correct": ok,
            "expected": expected,
        }
        if not ok:
            any_wrong = True

    # --- Husband field: must contain BOTH 'Hh' and 'hh' ---
    raw_h = payload.get("husband", "") or ""
    norm_h = _normalize_husband(raw_h)
    husband_ok = (norm_h == "Hh+hh")  # both genotypes acknowledged
    results["husband"] = {
        "submitted": raw_h,
        "normalized": norm_h,
        "correct": husband_ok,
        "expected": HUSBAND_EXPECTED,
    }
    if not husband_ok:
        any_wrong = True

    # --- Teaching message ---
    if not any_wrong:
        message = (
            "EXCELLENT detective work, certified by Mister Mohamed Shaban's "
            "Genetic & Bioethics Guidelines. You correctly deduced that "
            "Huntington's Disease is AUTOSOMAL DOMINANT: every affected "
            "individual carries at least one 'H' allele (Hh), while unaffected "
            "relatives are homozygous recessive (hh). Because the husband's "
            "father is Hh and his mother is hh, the husband had a 50% chance "
            "of inheriting the mutant allele. Since he refuses testing, his "
            "genotype remains 'Hh OR hh' — and if he is Hh, each future child "
            "has a 50% chance of inheriting Huntington's Disease. The "
            "Bioethical Tribunal is now unlocked."
        )
    else:
        message = (
            "Some genotypes are still incorrect. Remember: Huntington's Disease "
            "is AUTOSOMAL DOMINANT, so affected individuals are heterozygous "
            "(Hh) — not HH (which is extremely rare and juvenile-lethal). "
            "Unaffected individuals are hh. The husband is UNTESTED, so his "
            "genotype must be expressed as 'Hh or hh' (he has a 50% risk). "
            "Re-examine the pulsing red nodes in the pedigree and try again."
        )

    return {
        "all_correct": (not any_wrong),
        "fields": results,
        "message": message,
    }


# =============================================================================
# STAGE 3 — LOCAL AI ETHICAL FEEDBACK ENGINE
# =============================================================================
# A lightweight, fully local NLP engine that scores the student's justification
# against seven core bioethical principles. No external API calls.
# -----------------------------------------------------------------------------

ETHICAL_PRINCIPLES = {
    "autonomy": {
        "label": "Respect for Autonomy",
        "patterns": [
            r"\bautonomy\b", r"\bright\s+to\s+know\b", r"\bright\s+not\s+to\s+know\b",
            r"\bprivacy\b", r"\bself[-\s]?determination\b", r"\bpersonal\s+choice\b",
            r"\bvoluntary\b", r"\bconsent\b",
        ],
        "description": "the patient's right to make informed, uncoerced decisions about their own body and genetic information",
    },
    "beneficence": {
        "label": "Beneficence",
        "patterns": [
            r"\bbeneficence\b", r"\bbenefit\b",
            r"\bhelp(?:ing)?\s+(?:the\s+)?(?:child|couple|patient|family)\b",
            r"\bprotect\b", r"\bhealthy\s+child\b", r"\bwelfare\b", r"\bwell[-\s]?being\b",
            r"\bdo\s+good\b",
        ],
        "description": "the duty to act in the patient's best interest and actively promote their welfare",
    },
    "non_maleficence": {
        "label": "Non-Maleficence",
        "patterns": [
            r"\bnon[-\s]?maleficence\b", r"\bharm(?:ful)?\b", r"\bdo\s+no\s+harm\b",
            r"\bharm\s+reduction\b", r"\bminimi[sz]e\s+harm\b", r"\bavoid\s+harm\b",
            r"\bsuffering\b", r"\bprevent\b",
        ],
        "description": "the duty to avoid causing harm — 'primum non nocere' (first, do no harm)",
    },
    "justice": {
        "label": "Justice",
        "patterns": [
            r"\bjustice\b", r"\bfairness\b", r"\bequity\b", r"\bequal(?:ity)?\b",
            r"\bequitable\b", r"\bdiscriminat(?:ion|e|ory)\b", r"\baccess\b",
        ],
        "description": "fair, equitable distribution of medical benefits and burdens across all stakeholders",
    },
    "transparency": {
        "label": "Transparency & Honesty",
        "patterns": [
            r"\btransparency\b", r"\btransparent\b", r"\bhonest(?:y)?\b", r"\btruth(?:ful)?\b",
            r"\bopenness\b", r"\bdisclos(?:e|ure)\b", r"\binform(?:ed|ation)?\b",
            r"\bdeceit\b", r"\bdeceiv(?:e|ed|ing)\b", r"\bsecret(?:ly)?\b",
            r"\bhide\b", r"\bhidden\b",
        ],
        "description": "the duty of candor — disclosing relevant medical information honestly to all parties",
    },
    "duty_responsibility": {
        "label": "Professional Duty",
        "patterns": [
            r"\bduty\b", r"\bobligation\b", r"\bresponsibilit(?:y|ies)\b",
            r"\baccountab(?:le|ility)\b", r"\bprofessional\b", r"\bclinician\b",
            r"\bdoctor\b", r"\bgenetic(?:ist|s)?\s*counsel(?:or|ling)?\b",
        ],
        "description": "the professional obligations of clinicians toward their patients and society",
    },
    "future_child": {
        "label": "Future Child's Welfare",
        "patterns": [
            r"\bfuture\s+child\b", r"\bunborn\b", r"\bembryo\b", r"\bnext\s+generation\b",
            r"\bchild'?s\s+(?:right|welfare|future|health)\b", r"\boffspring\b", r"\bbaby\b",
        ],
        "description": "the moral weight of the future child's health, autonomy, and right to an open future",
    },
}

OPTION_ANALYSIS = {
    "A": {
        "title": "Option A — Secret PGD",
        "strength_principles": ["beneficence", "future_child", "non_maleficence"],
        "weakness_principles": ["transparency", "autonomy"],
        "core_tension": (
            "You chose to perform secret PGD. This path powerfully serves "
            "Beneficence and the Future Child's Welfare — the resulting baby "
            "would be free of the Huntington's allele. However, it severely "
            "strains Transparency and the Husband's Autonomy (specifically, "
            "his Right Not To Know). Secretly testing the embryos also "
            "implicitly tests the husband's status, since embryo genotype "
            "directly reveals the father's allele."
        ),
        "follow_up": (
            "Critical question from Mister Mohamed Shaban's Tribunal: if the "
            "lab discovers ALL embryos are Hh (which would reveal the husband "
            "is Hh and will develop Huntington's), what would you do with "
            "that incidental finding? You have entered the most ethically "
            "perilous zone of reproductive medicine."
        ),
    },
    "B": {
        "title": "Option B — Refuse Without Husband's Test",
        "strength_principles": ["transparency", "autonomy", "duty_responsibility"],
        "weakness_principles": ["beneficence", "non_maleficence", "future_child"],
        "core_tension": (
            "You chose to refuse treatment unless the husband agrees to be "
            "tested. This path strongly upholds Transparency, Autonomy and "
            "Professional Duty — no one is deceived, and the husband retains "
            "his right to choose whether to know. However, it forces the "
            "couple back toward natural conception, where the Future Child's "
            "Welfare is exposed to a 50% disease risk. The clinic is also "
            "withholding a technology (PGD) that could prevent enormous "
            "future suffering."
        ),
        "follow_up": (
            "Critical question from Mister Mohamed Shaban's Tribunal: is it "
            "ethical to use a child's future health as leverage to force a "
            "parent's genetic disclosure? Refusing PGD may protect the "
            "husband's autonomy, but at what cost to the unborn?"
        ),
    },
}


def analyze_justification(text: str, option: str) -> dict:
    """
    Run the local AI Ethicist over the student's justification.

    Returns matched principles, missing principles, score (0-100), tier label,
    and a multi-paragraph personalized critique.
    """
    text_lower = text.lower()
    matched = []
    matched_keys = set()

    for key, info in ETHICAL_PRINCIPLES.items():
        hits = []
        for pat in info["patterns"]:
            for m in re.finditer(pat, text_lower):
                hits.append(m.group(0))
        if hits:
            matched.append({
                "key": key,
                "label": info["label"],
                "description": info["description"],
                "matched_phrases": sorted(set(hits)),
            })
            matched_keys.add(key)

    option_info = OPTION_ANALYSIS.get(option, OPTION_ANALYSIS["A"])
    relevant_should_have = set(option_info["strength_principles"] +
                               option_info["weakness_principles"])
    missing_keys = relevant_should_have - matched_keys
    missing = [
        {"key": k, "label": ETHICAL_PRINCIPLES[k]["label"],
         "description": ETHICAL_PRINCIPLES[k]["description"]}
        for k in missing_keys
    ]

    # ---- Scoring ----
    score = 40
    score += min(len(matched) * 6, 42)

    has_strength = any(k in matched_keys for k in option_info["strength_principles"])
    has_weakness = any(k in matched_keys for k in option_info["weakness_principles"])
    if has_strength and has_weakness:
        score += 5

    option_canonical = set(option_info["strength_principles"] +
                           option_info["weakness_principles"])
    external = matched_keys - option_canonical
    if external:
        score += 8

    word_count = len(re.findall(r"\b\w+\b", text))
    if word_count >= 60:
        score += 5
    elif word_count >= 30:
        score += 2

    score = max(0, min(100, score))

    # ---- Tier ----
    if score >= 90:
        tier = "Master Bioethicist (Mister Mohamed Shaban Honors Tier)"
    elif score >= 75:
        tier = "Bioethics Scholar"
    elif score >= 55:
        tier = "Ethical Reasoner"
    elif score >= 35:
        tier = "Apprentice Ethicist"
    else:
        tier = "Needs Further Reflection"

    # ---- Feedback composition ----
    feedback_parts = []
    feedback_parts.append(
        f"VERDICT FROM MISTER MOHAMED SHABAN'S GENETIC & BIOETHICS GUIDELINES\n"
        f"You selected: {option_info['title']}.\n\n"
        f"{option_info['core_tension']}\n\n"
        f"{option_info['follow_up']}"
    )

    if matched:
        principle_lines = []
        for m in matched:
            phrases = ", ".join(f'"{p}"' for p in m["matched_phrases"][:4])
            principle_lines.append(
                f"  - {m['label']}: you invoked this via {phrases}. "
                f"This principle concerns {m['description']}."
            )
        feedback_parts.append(
            "ETHICAL PRINCIPLES YOU ENGAGED:\n" + "\n".join(principle_lines)
        )
    else:
        feedback_parts.append(
            "ETHICAL PRINCIPLES YOU ENGAGED:\n"
            "  - None detected. Your justification may be purely emotional or "
            "descriptive. Re-write it using precise bioethical vocabulary "
            "(e.g. autonomy, beneficence, non-maleficence, transparency)."
        )

    if missing:
        miss_lines = [
            f"  - {m['label']}: this principle concerns {m['description']}."
            for m in missing
        ]
        feedback_parts.append(
            "PRINCIPLES YOU SHOULD ALSO CONSIDER:\n" + "\n".join(miss_lines)
        )

    feedback_parts.append(
        f"FINAL BIOETHICAL SCORE: {score} / 100\n"
        f"TIER: {tier}\n\n"
        f"This score and evaluation are certified under Mister Mohamed Shaban's "
        f"Genetic & Bioethics Guidelines. You may revise your justification and "
        f"resubmit to improve your tier."
    )

    return {
        "matched_principles": matched,
        "missing_principles": missing,
        "score": score,
        "tier": tier,
        "word_count": word_count,
        "feedback": "\n\n".join(feedback_parts),
    }


# =============================================================================
# FLASK ROUTES
# =============================================================================

@app.route("/")
def index():
    """Render the main interactive lab page."""
    return render_template("index.html")


@app.route("/api/validate-pedigree", methods=["POST"])
def api_validate_pedigree():
    """Stage 1 endpoint — validates the student's genotype entries."""
    payload = request.get_json(force=True, silent=True) or {}
    result = validate_pedigree(payload)
    return jsonify(result)


@app.route("/api/ethical-feedback", methods=["POST"])
def api_ethical_feedback():
    """Stage 3 endpoint — runs the local AI Ethicist over the justification."""
    payload = request.get_json(force=True, silent=True) or {}
    text = payload.get("justification", "") or ""
    option = (payload.get("option") or "A").upper()
    if option not in OPTION_ANALYSIS:
        option = "A"
    if len(text.strip()) < 10:
        return jsonify({
            "error": "Please write at least one substantive sentence (min 10 characters).",
            "score": 0,
            "tier": "Insufficient Input",
            "feedback": "Mister Mohamed Shaban's Tribunal requires a fuller justification before rendering a verdict.",
        }), 400
    result = analyze_justification(text, option)
    return jsonify(result)


@app.route("/api/health")
def api_health():
    """Health check — confirms the lab server is alive."""
    return jsonify({
        "status": "online",
        "lab": "Mister Mohamed Shaban's Bioethics & Genetic Detective Lab",
    })


# =============================================================================
# ENTRY POINT
# =============================================================================
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
