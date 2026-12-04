"""Object language, metalanguage and the reference derivator.

Both languages share one AST. The object language uses artificial words and
only Atom/Not/And/All; the metalanguage is restricted English and also has
Or/Some, so that truth-conditionally equivalent rewrites can be expressed.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

NAMES = {"nol": "snow", "bir": "grass", "tak": "coal", "sep": "fire", "dun": "water", "vel": "salt"}
PREDICATES = {
    "zar": "white", "mik": "green", "lun": "black", "fes": "hot", "gor": "wet",
    "hib": "cold", "dax": "dark", "wug": "bright", "rin": "soft", "kob": "hard",
    "sul": "sweet", "tev": "salty", "pim": "heavy", "yod": "light", "jem": "dry",
}
VARIABLES = ("x", "y")
DOMAIN = tuple(NAMES.values())


@dataclass(frozen=True)
class Atom:
    pred: str
    term: str


@dataclass(frozen=True)
class Not:
    body: object


@dataclass(frozen=True)
class And:
    left: object
    right: object


@dataclass(frozen=True)
class Or:
    left: object
    right: object


@dataclass(frozen=True)
class All:
    var: str
    body: object


@dataclass(frozen=True)
class Some:
    var: str
    body: object


class ParseError(ValueError):
    pass


class _Tokens:
    def __init__(self, tokens: list[str]):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> str | None:
        index = self.pos + offset
        return self.tokens[index] if index < len(self.tokens) else None

    def take(self) -> str:
        token = self.peek()
        if token is None:
            raise ParseError("unexpected end")
        self.pos += 1
        return token

    def expect(self, token: str) -> None:
        if self.take() != token:
            raise ParseError(f"expected {token!r} at token {self.pos - 1}")

    def accept(self, *phrase: str) -> bool:
        if self.tokens[self.pos:self.pos + len(phrase)] == list(phrase):
            self.pos += len(phrase)
            return True
        return False

    def done(self) -> bool:
        return self.pos == len(self.tokens)


def _tokenize(text: str, extra: str = "") -> list[str]:
    tokens = re.findall(r"[A-Za-z]+|[()" + extra + "]", text)
    if "".join(tokens) != re.sub(r"\s+", "", text):
        raise ParseError("illegal character")
    return tokens


# ---------------------------------------------------------------- object language

def _obj_operand(node) -> str:
    text = show_object(node)
    return f"({text})" if isinstance(node, And) else text


def show_object(node) -> str:
    if isinstance(node, Atom):
        return f"{node.pred}({node.term})"
    if isinstance(node, Not):
        return "ne " + _obj_operand(node.body)
    if isinstance(node, All):
        return f"pantu {node.var} " + _obj_operand(node.body)
    if isinstance(node, And):
        return f"{_obj_operand(node.left)} ka {_obj_operand(node.right)}"
    raise TypeError(f"not an object-language node: {node!r}")


def parse_object(text: str):
    tokens = _Tokens(_tokenize(text))
    node = _obj_formula(tokens)
    if not tokens.done():
        raise ParseError("trailing tokens")
    return node


def _obj_formula(tokens: _Tokens):
    node = _obj_unary(tokens)
    while tokens.accept("ka"):
        node = And(node, _obj_unary(tokens))
    return node


def _obj_unary(tokens: _Tokens):
    if tokens.accept("ne"):
        return Not(_obj_unary(tokens))
    if tokens.accept("pantu"):
        var = tokens.take()
        if var not in VARIABLES:
            raise ParseError(f"bad variable {var!r}")
        return All(var, _obj_unary(tokens))
    if tokens.accept("("):
        node = _obj_formula(tokens)
        tokens.expect(")")
        return node
    pred = tokens.take()
    if pred not in PREDICATES:
        raise ParseError(f"unknown predicate {pred!r}")
    tokens.expect("(")
    term = tokens.take()
    if term not in NAMES and term not in VARIABLES:
        raise ParseError(f"unknown term {term!r}")
    tokens.expect(")")
    return Atom(pred, term)


# ---------------------------------------------------------------- derivation

def derive(node):
    """Reference derivator: the truth condition the axioms assign to a sentence.

    Applies one axiom per node (reference, satisfaction, ne, ka, pantu), so the
    result is the canonical right-hand side of the sentence's T-theorem.
    """
    if isinstance(node, Atom):
        return Atom(PREDICATES[node.pred], NAMES.get(node.term, node.term))
    if isinstance(node, Not):
        return Not(derive(node.body))
    if isinstance(node, And):
        return And(derive(node.left), derive(node.right))
    if isinstance(node, All):
        return All(node.var, derive(node.body))
    raise TypeError(f"not an object-language node: {node!r}")


def t_theorem(sentence: str) -> str:
    return f'"{sentence}" is true iff {show_meta(derive(parse_object(sentence)))}.'


# ---------------------------------------------------------------- metalanguage

def _meta_scope(node) -> str:
    text = show_meta(node)
    return f"({text})" if isinstance(node, (And, Or)) else text


def _meta_operand(node) -> str:
    text = show_meta(node)
    return text if isinstance(node, Atom) else f"({text})"


def show_meta(node) -> str:
    if isinstance(node, Atom):
        return f"{node.term} is {node.pred}"
    if isinstance(node, Not):
        return "it is not the case that " + _meta_scope(node.body)
    if isinstance(node, All):
        return f"for every {node.var}, " + _meta_scope(node.body)
    if isinstance(node, Some):
        return f"for some {node.var}, " + _meta_scope(node.body)
    if isinstance(node, And):
        return f"{_meta_operand(node.left)} and {_meta_operand(node.right)}"
    if isinstance(node, Or):
        return f"{_meta_operand(node.left)} or {_meta_operand(node.right)}"
    raise TypeError(f"not a formula: {node!r}")


_ADJECTIVES = set(PREDICATES.values())


def parse_meta(text: str):
    """Parse restricted English. Unary operators (negation, quantifiers) apply to
    the next atomic clause or parenthesised group; 'and' binds tighter than 'or'."""
    tokens = _Tokens([t.lower() for t in _tokenize(text, extra=",")])
    node = _meta_formula(tokens)
    if not tokens.done():
        raise ParseError("trailing tokens")
    return node


def _meta_formula(tokens: _Tokens):
    node = _meta_conj(tokens)
    while tokens.accept("or"):
        node = Or(node, _meta_conj(tokens))
    return node


def _meta_conj(tokens: _Tokens):
    node = _meta_unary(tokens)
    while tokens.accept("and"):
        node = And(node, _meta_unary(tokens))
    return node


def _meta_unary(tokens: _Tokens):
    if tokens.accept("it", "is", "not", "the", "case", "that") or tokens.accept("not"):
        return Not(_meta_unary(tokens))
    for phrase, kind in ((("for", "every"), All), (("for", "all"), All), (("for", "some"), Some)):
        if tokens.accept(*phrase):
            var = tokens.take()
            if var not in VARIABLES:
                raise ParseError(f"bad variable {var!r}")
            tokens.accept(",")
            return kind(var, _meta_unary(tokens))
    if tokens.accept("("):
        node = _meta_formula(tokens)
        tokens.expect(")")
        return node
    term = tokens.take()
    if term not in DOMAIN and term not in VARIABLES:
        raise ParseError(f"unknown term {term!r}")
    tokens.expect("is")
    negated = tokens.accept("not")
    adjective = tokens.take()
    if adjective not in _ADJECTIVES:
        raise ParseError(f"unknown adjective {adjective!r}")
    atom = Atom(adjective, term)
    return Not(atom) if negated else atom
