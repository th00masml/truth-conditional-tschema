"""Truth-conditional equivalence of metalanguage formulas over the fixed domain.

Every interpretation assigns each adjective an extension over DOMAIN. Two closed
formulas are equivalent iff they agree in all interpretations. The fast check
represents a formula's truth table as one integer bitset; `equivalent_naive`
enumerates interpretations one by one and serves as an independent cross-check.
"""
from __future__ import annotations

from itertools import product

from .language import DOMAIN, VARIABLES, All, And, Atom, Not, Or, Some

MAX_FACTS = 18  # every accepted condition is also checked by naive enumeration of 2**18 interpretations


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


def _memo_key(node, env: dict, free: dict) -> tuple:
    """A node's value depends only on its free variables, so nested quantifiers
    are evaluated at most once per assignment to those (at most two) variables."""
    if id(node) not in free:
        free[id(node)] = sorted(free_variables(node))
    return (id(node), *(env.get(var) for var in free[id(node)]))


def _table(node, env: dict, columns: dict, full: int, memo: dict, free: dict) -> int:
    if isinstance(node, Atom):
        return columns[(node.pred, env.get(node.term, node.term))]
    key = _memo_key(node, env, free)
    if key in memo:
        return memo[key]
    if isinstance(node, Not):
        result = full & ~_table(node.body, env, columns, full, memo, free)
    elif isinstance(node, And):
        result = _table(node.left, env, columns, full, memo, free) & _table(node.right, env, columns, full, memo, free)
    elif isinstance(node, Or):
        result = _table(node.left, env, columns, full, memo, free) | _table(node.right, env, columns, full, memo, free)
    else:
        result = full if isinstance(node, All) else 0
        for thing in DOMAIN:
            table = _table(node.body, {**env, node.var: thing}, columns, full, memo, free)
            result = result & table if isinstance(node, All) else result | table
    memo[key] = result
    return result


def equivalent(a, b) -> bool:
    relevant = _check(a, b)
    rows = 1 << len(relevant)
    full = (1 << rows) - 1
    # Column i is the set of rows (interpretations) in which fact i holds.
    columns = {fact: full // ((1 << (1 << i)) + 1) << (1 << i) for i, fact in enumerate(relevant)}
    return _table(a, {}, columns, full, {}, {}) == _table(b, {}, columns, full, {}, {})


def holds(node, world: dict, env: dict | None = None, memo: dict | None = None, free: dict | None = None) -> bool:
    env = env or {}
    memo = {} if memo is None else memo
    free = {} if free is None else free
    if isinstance(node, Atom):
        return world[(node.pred, env.get(node.term, node.term))]
    key = _memo_key(node, env, free)
    if key not in memo:
        if isinstance(node, Not):
            memo[key] = not holds(node.body, world, env, memo, free)
        elif isinstance(node, And):
            memo[key] = holds(node.left, world, env, memo, free) and holds(node.right, world, env, memo, free)
        elif isinstance(node, Or):
            memo[key] = holds(node.left, world, env, memo, free) or holds(node.right, world, env, memo, free)
        else:
            results = [holds(node.body, world, {**env, node.var: thing}, memo, free) for thing in DOMAIN]
            memo[key] = all(results) if isinstance(node, All) else any(results)
    return memo[key]


def equivalent_naive(a, b) -> bool:
    relevant = _check(a, b)
    free: dict = {}
    for values in product((False, True), repeat=len(relevant)):
        world = dict(zip(relevant, values))
        if holds(a, world, free=free) != holds(b, world, free=free):
            return False
    return True
