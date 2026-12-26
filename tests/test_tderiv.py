"""Tests for the compositional T-theorem benchmark. Run: python tests/test_tderiv.py (or pytest)."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tderiv import prereg  # noqa: E402
from tderiv.fixtures import OUT, digest, generate, serialize  # noqa: E402
from tderiv.language import (  # noqa: E402
    NAMES, PREDICATES, All, And, Atom, Not, ParseError, derive, parse_meta, parse_object, show_meta, show_object, t_theorem,
)
from tderiv.rawfile import read_rows  # noqa: E402
from tderiv.report import render, score_rows, summarize  # noqa: E402
from tderiv.run import run  # noqa: E402
from tderiv.score import classify  # noqa: E402
from tderiv.semantics import MAX_FACTS, equivalent, equivalent_naive  # noqa: E402
from tderiv.stats import bootstrap_drop, model_verdict, thesis_verdict  # noqa: E402


def test_object_grouping():
    assert parse_object("ne zar(nol) ka mik(bir)") == And(Not(Atom("zar", "nol")), Atom("mik", "bir"))
    assert parse_object("ne (zar(nol) ka mik(bir))") == Not(And(Atom("zar", "nol"), Atom("mik", "bir")))
    assert parse_object("pantu x zar(x) ka mik(nol)") == And(All("x", Atom("zar", "x")), Atom("mik", "nol"))
    for bad in ["zar(nol", "zar(snow)", "foo(nol)", "pantu z zar(z)", "zar(nol) ka", "zar(nol)!"]:
        try:
            parse_object(bad)
        except ParseError:
            continue
        raise AssertionError(f"accepted {bad!r}")


def test_round_trips_and_derivation():
    for item in generate():
        tree = parse_object(item["sentence"])
        assert show_object(tree) == item["sentence"]
        assert parse_meta(show_meta(derive(tree))) == derive(tree)
        assert item["gold"] == t_theorem(item["sentence"])
    assert t_theorem("ne pantu y dax(y)") == '"ne pantu y dax(y)" is true iff it is not the case that for every y, y is dark.'


def test_meta_parser_variants():
    gold = derive(parse_object("ne zar(nol)"))
    assert parse_meta("snow is not white") == gold
    assert parse_meta("NOT (Snow is white)") == gold
    assert parse_meta("for all x x is white") == All("x", Atom("white", "x"))
    for bad in ["nol is white", "snow is zar", "snow white", "for every z, z is white", "snow is white and"]:
        try:
            parse_meta(bad)
        except ParseError:
            continue
        raise AssertionError(f"accepted {bad!r}")


def test_equivalence_agrees_with_naive_checker():
    rng = random.Random(0)
    things, adjectives = list(NAMES.values()), list(PREDICATES.values())[:2]

    def formula(depth, variables=()):
        if depth == 0 or rng.random() < 0.25:
            return f"{rng.choice(things[:2] + list(variables))} is {rng.choice(adjectives)}"
        kind = rng.choice(["not", "and", "or", "all", "some"])
        if kind == "not":
            return f"not ({formula(depth - 1, variables)})"
        if kind in ("and", "or"):
            return f"({formula(depth - 1, variables)}) {kind} ({formula(depth - 1, variables)})"
        return f"for {'every' if kind == 'all' else 'some'} x, ({formula(depth - 1, variables + ('x',))})"

    verdicts = set()
    for _ in range(300):
        a, b = parse_meta(formula(2)), parse_meta(formula(2))
        assert equivalent(a, b) == equivalent_naive(a, b)
        assert equivalent(a, a)
        verdicts.add(equivalent(a, b))
    assert verdicts == {True, False}


def test_nested_quantifiers_are_cheap():
    import time

    deep = "for every x, for some y, " * 12 + "(x is white and y is green)"
    started = time.perf_counter()
    assert equivalent(parse_meta(deep), parse_meta(deep))
    assert equivalent_naive(parse_meta(deep), parse_meta("for every x, for some y, (x is white and y is green)"))
    s = "pantu x zar(x)"
    assert classify(f'"{s}" is true iff ' + "for every x, " * 20 + "x is white.", s)["class"] == "correct"
    assert time.perf_counter() - started < 20


def test_fact_limit():
    s = "pantu x zar(x)"
    adjectives = list(PREDICATES.values())
    wide = " and ".join(f"(for every x, x is {adj})" for adj in adjectives[: MAX_FACTS // 6 + 1])
    result = classify(f'"{s}" is true iff {wide}.', s)
    assert result["class"] == "malformed" and "facts" in result["reason"]


def test_classify():
    s = "ne (zar(nol) ka mik(bir))"
    gold = t_theorem(s)
    assert classify(gold, s) == {"class": "correct", "derived_form": True, "reason": "", "matcher_disagreement": False}
    rewritten = classify(f'"{s}" is true iff snow is not white or grass is not green', s)
    assert (rewritten["class"], rewritten["derived_form"]) == ("correct", False)
    assert classify(f'"{s}" is true iff (it is not the case that snow is white) and grass is green.', s)["class"] == "wrong"
    assert classify(f'"{s}" is true iff x is white.', s)["reason"] == "free variable"
    assert classify(f'"ne zar(nol)" is true iff snow is not white.', s)["class"] == "malformed"
    assert classify(f'"{s}" is true iff ne snow is white.', s)["class"] == "malformed"
    assert classify("", s)["class"] == "malformed"
    assert classify(gold + "\nextra commentary", s)["class"] == "correct"
    # quantifier scope: unparenthesised conjunction leaves the second x free
    q = "pantu x (zar(x) ka mik(x))"
    assert classify(f'"{q}" is true iff for every x, x is white and x is green.', q)["class"] == "wrong"
    assert classify(f'"{q}" is true iff (for every x, x is white) and (for every y, y is green).', q)["class"] == "correct"


def test_fixtures_match_prereg():
    items = generate()
    assert serialize(items) == OUT.read_text(), "data/tderiv_fixtures.jsonl is stale: rerun tderiv.fixtures"
    counts = {}
    for item in items:
        counts[(item["cell"], item["structure"])] = counts.get((item["cell"], item["structure"]), 0) + 1
    assert counts == (
        {("sanity", n): prereg.SANITY_ITEMS_PER_STRUCTURE for n in prereg.SANITY}
        | {("demonstrated", n): prereg.ITEMS_PER_STRUCTURE for n in prereg.DEMONSTRATED}
        | {("novel", n): prereg.ITEMS_PER_STRUCTURE for n in prereg.NOVEL}
    )
    assert len({item["sentence"] for item in items}) == len(items)
    lexicon = set(NAMES) | set(PREDICATES)
    for item in items:
        words = lambda text: set(text.replace("(", " ").replace(")", " ").split()) & lexicon
        for demo in item["demos"]:
            assert not words(item["sentence"]) & words(demo), item["id"]
        assert item["prompt"].endswith(f"Sentence: {item['sentence']}\nT-theorem:")
        assert item["gold"] not in item["prompt"]


def test_prereg_document_in_sync():
    text = (ROOT / "PREREG.md").read_text()
    assert digest(OUT.read_text()) == prereg.FIXTURES_SHA256 and prereg.FIXTURES_SHA256 in text
    k = len(prereg.MODEL_ROSTER)
    for phrase in [
        f"{prereg.ITEMS_PER_STRUCTURE} items per structure",
        f"{prereg.SANITY_ITEMS_PER_STRUCTURE} per structure in the sanity cell",
        f"k = {k}.",
        f"at most {prereg.MAX_NEW_TOKENS} new tokens",
        f"{prereg.BOOTSTRAP_RESAMPLES:,} resamples",
        f"level 1 \u2212 {prereg.FAMILY_ALPHA}/{k}",
        f"demonstrated accuracy below {prereg.FLOOR:.2f}",
        f"interval lower bound \u2265 {prereg.SUPPORT_LOWER_PP:g}.",
        f"d < {prereg.REFUTE_POINT_PP:g} and interval upper bound < {prereg.REFUTE_UPPER_PP:g}.",
        f"more than {prereg.MAX_MATCHER_DISAGREEMENT:.0%} of a model's items",
        f"more than {MAX_FACTS} adjective-thing facts",
    ]:
        assert phrase in text, phrase
    for model in prereg.MODEL_ROSTER:
        assert model in text
    for template in {**prereg.DEMONSTRATED, **prereg.NOVEL}.values():
        assert f"`{template}`" in text
    assert f"seed {prereg.SEED}" in text


def test_bootstrap_and_decision_rule():
    k = 3
    big_drop = model_verdict([True] * 110 + [False] * 10, [True] * 50 + [False] * 70, k)
    assert big_drop["verdict"] == "supported" and abs(big_drop["d"] - 50) < 1e-9
    assert big_drop["lower"] < big_drop["d"] < big_drop["upper"]
    assert abs(big_drop["level"] - (1 - 0.05 / 3)) < 1e-12
    assert model_verdict([True] * 110 + [False] * 10, [True] * 109 + [False] * 11, k)["verdict"] == "refuted"
    # d = 25 pp but the interval reaches below 20 pp
    assert model_verdict([True] * 108 + [False] * 12, [True] * 78 + [False] * 42, k)["verdict"] == "inconclusive"
    assert model_verdict([True] * 50 + [False] * 70, [False] * 120, k)["verdict"] == "excluded"
    wide = bootstrap_drop([True] * 60 + [False] * 60, [True] * 60 + [False] * 60, level=1 - 0.05 / 3)
    narrow = bootstrap_drop([True] * 60 + [False] * 60, [True] * 60 + [False] * 60, level=0.95)
    assert wide["lower"] <= narrow["lower"] and wide["upper"] >= narrow["upper"]
    assert wide == bootstrap_drop([True] * 60 + [False] * 60, [True] * 60 + [False] * 60, level=1 - 0.05 / 3)

    assert thesis_verdict(["refuted", "excluded", "excluded"]) == "inconclusive"
    assert thesis_verdict(["refuted", "supported", "excluded"]) == "refuted"
    assert thesis_verdict(["supported", "supported", "excluded"]) == "supported"
    assert thesis_verdict(["supported", "inconclusive", "supported"]) == "inconclusive"


def test_end_to_end_with_simulated_models():
    items = generate()
    text = serialize(items)

    def rows(model, answer, sha=prereg.FIXTURES_SHA256, model_digest="d1"):
        return score_rows([
            item | {"model": model, "model_digest": model_digest, "fixtures_sha256": sha, "output": answer(item)}
            for item in items
        ])

    oracle = lambda item: item["gold"]
    pattern_matcher = lambda item: item["gold"] if item["cell"] != "novel" else f'"{item["sentence"]}" is true iff snow is white.'
    a, b, c = prereg.MODEL_ROSTER
    good = {model: rows(model, oracle) for model in (a, b, c)}
    refuted = summarize(good[a] + good[b] + good[c], text)
    assert refuted["valid"] and refuted["thesis"] == "refuted"
    supported = summarize(rows(a, pattern_matcher) + rows(b, pattern_matcher) + rows(c, lambda item: ""), text)
    assert supported["thesis"] == "supported" and supported["models"][c]["verdict"] == "excluded"
    assert supported["models"][a]["novel_accuracy"] == 0 and "supported" in render(supported)
    assert "prompt" not in good[a][0]
    incomplete = summarize(good[a] + good[b][:-1] + good[c], text)
    assert not incomplete["valid"] and incomplete["thesis"] == "invalid run"
    assert "Invalid run" in render(incomplete)
    def everyone(**changes):
        return [row | changes for row in good[a]] + good[b] + good[c]

    assert "different fixtures" in summarize(everyone(fixtures_sha256="old"), text)["problems"][0]
    assert "different fixtures" in summarize(everyone(cell="novel"), text)["problems"][0]
    assert "digest" in summarize(everyone(model_digest=""), text)["problems"][0]
    assert "digest" in summarize(everyone()[:-1] + [good[c][-1] | {"model_digest": "d2"}], text)["problems"][0]
    assert "preregistered hash" in summarize(everyone(), text.replace("snow", "sn0w"))["problems"][0]
    assert not summarize(everyone(), text, truncated=True)["valid"]


def test_run_against_fake_ollama():
    import tempfile
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    requests = []

    class Handler(BaseHTTPRequestHandler):
        def _send(self, payload):
            body = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._send({"models": [{"name": "fake:1", "digest": "abc123"}]})

        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(request)
            sentence = request["messages"][0]["content"].rsplit("Sentence: ", 1)[1].split("\n")[0]
            self._send({"message": {"content": t_theorem(sentence) + "\n"}})

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    host = f"http://127.0.0.1:{server.server_port}"
    items = generate()[:6]
    try:
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "raw.jsonl"
            def refused(needle, *args, **kwargs):
                try:
                    run(*args, **kwargs)
                except SystemExit as error:
                    assert needle in str(error), error
                else:
                    raise AssertionError(f"not refused: {needle}")

            run(["fake:1", "fake:1"], items[:3], out, "sha", host=host)  # a repeated model is asked once
            with out.open("a") as handle:
                handle.write('{"model": "fake:1", "id": "tderiv_00')  # interrupted write
            assert read_rows(out)[1]
            run(["fake:1"], items, out, "sha", host=host)  # repairs the tail, asks only the missing three
            rows, truncated = read_rows(out)
            assert not truncated
            refused("absent:1", ["absent:1"], items, out, "sha", host=host)
            refused("different fixtures", ["fake:1"], items, out, "other", host=host)
            out.write_text(out.read_text().replace("abc123", "zzz999"))
            refused("different digest", ["fake:1"], items, out, "sha", host=host)
    finally:
        server.shutdown()
    assert [r["id"] for r in rows] == [i["id"] for i in items] and len(requests) == 6
    assert all(r["fixtures_sha256"] == "sha" for r in rows)
    assert all(r["model_digest"] == "abc123" and classify(r["output"], r["sentence"])["class"] == "correct" for r in rows)
    assert requests[0]["options"] == {"temperature": 0, "seed": prereg.SEED, "num_predict": prereg.MAX_NEW_TOKENS}
    assert requests[0]["stream"] is False


if __name__ == "__main__":
    for name, test in sorted(globals().items()):
        if name.startswith("test_"):
            test()
            print(f"ok {name}")
