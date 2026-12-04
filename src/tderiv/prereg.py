"""Preregistered constants. PREREG.md documents these; tests keep the two in sync."""
from __future__ import annotations

SEED = 20261204
FIXTURES_SHA256 = "d5aa2e820c99c95cef3db535485c00c864843261068fe685b33215a747b6ab82"
ITEMS_PER_STRUCTURE = 30
SANITY_ITEMS_PER_STRUCTURE = 10

# Structure name -> template. P, Q are distinct predicates; a, b distinct names; v a variable.
DEMONSTRATED = {
    "neg_neg": "ne ne P(a)",
    "neg_left_conj": "ne P(a) ka Q(b)",
    "neg_right_conj": "P(a) ka ne Q(b)",
    "all_conj": "pantu v (P(v) ka Q(v))",
}
NOVEL = {
    "neg_conj": "ne (P(a) ka Q(b))",
    "all_neg": "pantu v ne P(v)",
    "neg_all": "ne pantu v P(v)",
    "conj_all": "P(a) ka pantu v Q(v)",
}
SANITY = {
    "atom": "P(a)",
    "neg": "ne P(a)",
    "conj": "P(a) ka Q(b)",
    "all": "pantu v P(v)",
}

MODEL_ROSTER = (
    "qwen2.5:7b-instruct",
    "qwen2.5:14b-instruct",
    "llama3.1:8b-instruct-q4_K_M",
)

FLOOR = 0.50              # minimum accuracy on demonstrated structures
SUPPORT_LOWER_PP = 20.0   # supported: adjusted CI lower bound >= this
REFUTE_POINT_PP = 5.0     # refuted: d < this ...
REFUTE_UPPER_PP = 10.0    # ... and adjusted CI upper bound < this
FAMILY_ALPHA = 0.05       # Bonferroni: per-model level is 1 - FAMILY_ALPHA / len(MODEL_ROSTER)
BOOTSTRAP_RESAMPLES = 10_000
MAX_MATCHER_DISAGREEMENT = 0.02
MAX_NEW_TOKENS = 96
