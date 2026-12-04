"""Preregistered constants. PREREG.md documents these; tests keep the two in sync."""
from __future__ import annotations

SEED = 20261204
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
    "mlx-community/Qwen2.5-3B-Instruct-4bit",
    "mlx-community/Qwen2.5-7B-Instruct-4bit",
    "mlx-community/Meta-Llama-3.1-8B-Instruct-4bit",
)

FLOOR = 0.50              # minimum accuracy on demonstrated structures
SUPPORT_LOWER_PP = 20.0   # supported: adjusted CI lower bound >= this
REFUTE_POINT_PP = 5.0     # refuted: d < this ...
REFUTE_UPPER_PP = 10.0    # ... and adjusted CI upper bound < this
FAMILY_ALPHA = 0.05       # Bonferroni: per-model level is 1 - FAMILY_ALPHA / len(MODEL_ROSTER)
BOOTSTRAP_RESAMPLES = 10_000
MAX_MATCHER_DISAGREEMENT = 0.02
MAX_NEW_TOKENS = 96
