"""Truth-conditional equivalence of metalanguage formulas over the fixed domain.

Every interpretation assigns each adjective an extension over DOMAIN. Two closed
formulas are equivalent iff they agree in all interpretations. The fast check
represents a formula's truth table as one integer bitset; `equivalent_naive`
enumerates interpretations one by one and serves as an independent cross-check.
"""
from __future__ import annotations

from itertools import product

from .language import DOMAIN, VARIABLES, All, And, Atom, Not, Or, Some

MAX_FACTS = 24  # 2**24 interpretations of the relevant facts is the largest table built


class FreeVariable(ValueError):
    pass


class TooLarge(ValueError):
    pass


def free_variables(node, bound: frozenset = frozenset()) -> set[str]:
    if isinstance(node, Atom):
        return {node.term} if node.term in VARIABLES and node.term not in bound else set()
    if isinstance(node, Not):
        return free_variables(node.body, bound)
    if isinstance(node, (And, Or)):
        return free_variables(node.left, bound) | free_variables(node.right, bound)
    return free_variables(node.body, bound | {node.var})


def facts(node) -> set[tuple[str, str]]:
    """The (adjective, thing) facts whose truth can matter to the formula."""
    if isinstance(node, Atom):
        things = DOMAIN if node.term in VARIABLES else (node.term,)
        return {(node.pred, thing) for thing in things}
    if isinstance(node, Not):
        return facts(node.body)
    if isinstance(node, (And, Or)):
        return facts(node.left) | facts(node.right)
    return facts(node.body)


def _check(a, b) -> list[tuple[str, str]]:
    for node in (a, b):
        if free_variables(node):
            raise FreeVariable(sorted(free_variables(node)))
    relevant = sorted(facts(a) | facts(b))
    if len(relevant) > MAX_FACTS:
        raise TooLarge(len(relevant))
    return relevant


def _table(node, env: dict, columns: dict, full: int) -> int:
    if isinstance(node, Atom):
        return columns[(node.pred, env.get(node.term, node.term))]
    if isinstance(node, Not):
        return full & ~_table(node.body, env, columns, full)
    if isinstance(node, And):
        return _table(node.left, env, columns, full) & _table(node.right, env, columns, full)
    if isinstance(node, Or):
        return _table(node.left, env, columns, full) | _table(node.right, env, columns, full)
    tables = [_table(node.body, {**env, node.var: thing}, columns, full) for thing in DOMAIN]
    result = full if isinstance(node, All) else 0
    for table in tables:
        result = result & table if isinstance(node, All) else result | table
    return result


def equivalent(a, b) -> bool:
    relevant = _check(a, b)
    rows = 1 << len(relevant)
    full = (1 << rows) - 1
    # Column i is the set of rows (interpretations) in which fact i holds.
    columns = {fact: full // ((1 << (1 << i)) + 1) << (1 << i) for i, fact in enumerate(relevant)}
    return _table(a, {}, columns, full) == _table(b, {}, columns, full)


def holds(node, world: dict, env: dict | None = None) -> bool:
    env = env or {}
    if isinstance(node, Atom):
        return world[(node.pred, env.get(node.term, node.term))]
    if isinstance(node, Not):
        return not holds(node.body, world, env)
    if isinstance(node, And):
        return holds(node.left, world, env) and holds(node.right, world, env)
    if isinstance(node, Or):
        return holds(node.left, world, env) or holds(node.right, world, env)
    results = (holds(node.body, world, {**env, node.var: thing}) for thing in DOMAIN)
    return all(results) if isinstance(node, All) else any(results)


def equivalent_naive(a, b) -> bool:
    relevant = _check(a, b)
    for values in product((False, True), repeat=len(relevant)):
        world = dict(zip(relevant, values))
        if holds(a, world) != holds(b, world):
            return False
    return True
