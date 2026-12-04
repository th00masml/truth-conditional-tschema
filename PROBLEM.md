# Problem: Compositional T-theorem derivation from a finite axiom set

Status: thesis chosen 2026-12-04. Items, derivator, scorer and decision rule are implemented in `src/tderiv/` and preregistered in `PREREG.md`. No model has been run yet. The flat modules in `src/` implement the superseded benchmark described at the end of this file.

## Why the old question was replaced

The first version asked whether a decode-time set constraint shifts failures from malformed outputs into valid-but-wrong T-sentences. That question was trivial in two ways. The object language was a fragment of the metalanguage, so the right-hand side of each T-sentence was a copy of the quoted string, not a translation. And the trie mask allowed only members of a closed set, so any remaining error was valid-but-wrong by construction. The result could not have come out otherwise.

## Historical anchor

Davidson (1967) proposed that a theory of meaning for a language can take the form of a finitely axiomatized Tarskian truth theory whose theorems are T-sentences, one for each of the unboundedly many sentences of the language. The theory earns that role because each T-theorem is derived compositionally from axioms for the finitely many primitive expressions. A system that only produces T-sentence-shaped strings for forms it has seen does not have such a theory; a system that derives correct T-theorems for novel combinations of known parts behaves as if it does.

This project tests the second, stronger property.

## Thesis

When an LLM is given a finite axiom set for an artificial object language in context, together with worked T-theorems for some syntactic structures, its accuracy at producing truth-conditionally correct T-theorems is at least 20 percentage points lower on novel structures (combinations of the same operators not shown in the demonstrations) than on demonstrated structures, at matched operator count.

## What would refute it

The model roster is fixed in `PREREG.md` before any run; let k be its size. For each model on the roster that passes the floor guard below, compute d = accuracy(demonstrated structures) − accuracy(novel structures) at operator count 2. The two cells contain different items, so the interval is an unpaired percentile bootstrap: resample items with replacement within each cell independently (10,000 resamples, seed fixed in code). The interval is Bonferroni-adjusted for the roster size, at level 1 − 0.05/k.

Per model:

- Supported: the adjusted CI lower bound is ≥ 20 pp.
- Refuted: d < 5 pp and the adjusted CI upper bound is < 10 pp.
- Anything else is reported as inconclusive for that model, not rounded toward either side.

Thesis as a whole, rules applied in this order:

1. If fewer than two roster models pass the floor guard, the run is inconclusive.
2. Otherwise, if at least one eligible model is refuted, the thesis is refuted.
3. Otherwise, if every eligible model is supported, the thesis is supported.
4. Otherwise the run is inconclusive.

Floor guard: a model with accuracy below 50% on demonstrated structures at operator count 2 is excluded, because a floor leaves no room for a drop. Excluded models are reported with their numbers. Models cannot be added to or removed from the roster after the first run.

## Object language

Lexicon (artificial words, so the right-hand side cannot be produced by copying):

- Names: 6 names, each with a reference axiom, e.g. `Ref("nol") = snow`.
- One-place predicates: 15, each with a satisfaction axiom, e.g. `s satisfies "zar" t iff Ref_s(t) is white`.
- Connectives: negation `ne φ`, conjunction `φ ka ψ`.
- Quantifier: `pantu x φ` (universal), with variables `x`, `y` and the standard satisfaction clause over sequences.
- Domain: finite, fixed in the prompt, so every T-theorem's right-hand side has a decidable truth value in every model.

The axiom set is printed in full in every prompt and is identical across items. Lexical items in the demonstrations are disjoint from those in the test item, so a demonstration cannot be copied with a word swap.

## Structures

Operator count is the number of occurrences of `ne`, `ka` and `pantu`.

- Demonstrated (count 2): `ne ne P(a)`, `ne P(a) ka Q(b)`, `P(a) ka ne Q(b)`, `pantu v (P(v) ka Q(v))`.
- Novel (count 2): the same operators in arrangements never shown: `ne (P(a) ka Q(b))`, `pantu v ne P(v)`, `ne pantu v P(v)`, `P(a) ka pantu v Q(v)`.
- Count 0 and 1 items are included as a sanity check and are not part of the test.

`PREREG.md` fixes the partition, the item counts (30 per structure, 120 per cell), the fixture file hash and the model roster. The lexicon has 15 predicates rather than 6 so that the one-predicate quantified structures have 30 distinct sentences each.

## Scoring

The output must have the form `"S" is true iff R`, where S is the target sentence and R is an English sentence in a restricted grammar that a parser maps to a first-order formula over the domain. The grammar is richer than the object language (it also has "or", "for some" and "is not"), so that an equivalent rewrite such as a De Morgan form can be stated.

- correct: R is logically equivalent to the derived truth condition, checked by enumerating all models over the finite domain.
- derived_form: correct and structurally identical to the output of the reference derivator (reported separately; this is the Davidsonian canonical-proof reading, and the gap between correct and derived_form is itself informative).
- wrong: parses, but not equivalent.
- wrong also covers a condition with a free variable, e.g. a quantifier whose scope was not parenthesised.
- malformed: does not parse, the left-hand side is not the target sentence, or the condition mentions more than 24 adjective-thing facts (the equivalence checker's limit; a derived condition needs at most 12).

Primary metric: correct. The reference derivator, parser and equivalence checker are deterministic code with unit tests (`tests/test_tderiv.py`). Equivalence is checked twice, by a bitset truth table and by naive enumeration, and the disagreement count is reported.

## Secondary question (not part of the thesis)

Not implemented. Does a grammar-constrained decode arm (mask over the restricted English grammar for R, not over a closed set of strings) change d? The existing `TSchemaSetConstraint` in `src/constraint.py` is a byte trie over exact strings and cannot express a grammar, so this arm needs a new grammar-aware prefix constraint; only the logits-processor binding in `src/mlx_binding.py` is reusable. It is reported descriptively.

## Known risks

- Small models (0.5B, 1.5B) may fail the floor guard. Larger models are needed on the roster; branch `th00masml/friendly-cray-h0vxpc` adds some but is not merged.
- English paraphrase of R must be restricted enough to parse reliably; matcher disagreements above 2% of items invalidate the run.
- Models may solve novel structures by rewriting to a demonstrated equivalent (e.g. pushing negation inward). That still counts as correct, which is intended: the question is truth-conditional correctness, and derived_form captures the stricter reading.

## Related work

Tarski (1944) for Convention T; Davidson (1967) for truth theories as theories of meaning; Lake and Baroni (2018, SCAN) and Kim and Linzen (2020, COGS) for compositional generalization splits of the kind used here.

## Superseded question (first version)

160 fixtures over a closed inventory of English subject–predicate sentences, homophonic T-sentences (`"Snow is white" is true iff Snow is white.`), five arms including a trie mask over the closed set of gold strings, two Qwen2.5 models on MLX. The only recorded run is invalid (broken decode mask, see RESULTS.md).
