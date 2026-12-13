import random
import unittest
from fractions import Fraction

import agent.allocate as A
from agent.allocate import Block, CapGroup, Item, Problem, check_feasible, is_laminar, solve
from tests.reference import brute_force


def P(budget, items, groups=(), max_blocks=None):
    return Problem(budget, dict(items), list(groups), max_blocks)


def lin(k, rate, cap, fundable=True):
    return (k, Item(k, Fraction(rate), cap, None, fundable, [] if fundable else ["x"]))


def blk(k, price, value):
    return (k, Item(k, Fraction(0), None, Block(price, Fraction(value))))


def rand_problem(rng, allow_nonlaminar=True):
    n = rng.randint(1, 4)
    items = {}
    for i in range(n):
        k = (f"a{i}", "s")
        if rng.random() < 0.3:
            items[k] = Item(k, Fraction(0), None, Block(rng.randint(2, 9), Fraction(rng.randint(1, 20))), rng.random() < 0.9)
        else:
            items[k] = Item(k, Fraction(rng.choice([-1, 0, 1, 2, 3, 3]), rng.choice([1, 2, 3])), rng.randint(0, 6), None, rng.random() < 0.9)
    keys = sorted(items)
    groups = []
    for g in range(rng.randint(0, 3)):
        mem = frozenset(rng.sample(keys, rng.randint(1, len(keys))))
        groups.append(CapGroup(f"g{g}", mem, rng.randint(0, 10)))
    if not allow_nonlaminar:
        groups = [g for i, g in enumerate(groups) if is_laminar(groups[: i + 1])]
    return P(rng.randint(0, 15), items.items(), groups, rng.choice([None, None, 1, 2]))


class OptimizerVersusIndependentReference(unittest.TestCase):
    def check(self, p):
        s = solve(p)
        check_feasible(p, s)
        ref_v, _ = brute_force(p)
        self.assertEqual(s.value, ref_v, f"value differs: solver {s.value} ({s.method}) vs reference {ref_v}")
        return s

    def test_600_random_laminar_problems_match_exhaustive_search(self):
        rng, methods = random.Random(2026), set()
        for _ in range(600):
            methods.add(self.check(rand_problem(rng, allow_nonlaminar=False)).method)
        self.assertEqual(methods, {"block_enumeration_x_best_first"})

    def test_600_random_problems_including_overlapping_caps_match_exhaustive_search(self):
        rng, methods = random.Random(77), set()
        for _ in range(600):
            methods.add(self.check(rand_problem(rng)).method)
        self.assertIn("exact_dp", methods)                       # non-laminar instances were routed to the exact fallback

    def test_adversarial_independent_seed_with_heavy_ties(self):
        rng = random.Random(424242)
        for _ in range(300):
            items = {(f"a{i}", "s"): Item((f"a{i}", "s"), Fraction(2), rng.randint(1, 4), None, True) for i in range(rng.randint(2, 4))}
            keys = sorted(items)
            groups = [CapGroup("g", frozenset(keys[: rng.randint(1, len(keys))]), rng.randint(1, 8)), CapGroup("h", frozenset(keys[-2:]), rng.randint(1, 8))]
            self.check(P(rng.randint(1, 12), items.items(), groups))

    # --- hand-built counterexamples ------------------------------------------------------------------------------------------------------
    def test_density_greedy_fails_but_solver_is_optimal(self):
        p = P(100, [blk("A", 60, 120), blk("B", 50, 95), blk("C", 50, 95)])
        s = self.check(p)
        self.assertEqual(s.value, 190)
        self.assertEqual(sorted(s.allocations), ["B", "C"])
        naive = 120                                              # density-greedy takes A ($60), then nothing else fits
        self.assertLess(naive, s.value)

    def test_partially_overlapping_shared_caps_exact_and_better_than_best_first(self):
        # a:3.0 b:2.0 c:2.0 ; shared {a,b}<=6, shared {b,c}<=6, caps 6 each, budget 12
        items = [lin("a", 3, 6), lin("b", 2, 6), lin("c", 2, 6)]
        groups = [CapGroup("ab", frozenset("ab"), 6), CapGroup("bc", frozenset("bc"), 6)]
        s = self.check(P(12, items, groups))
        self.assertFalse(is_laminar(groups))
        self.assertEqual((s.method, s.optimal, s.value), ("exact_dp", True, 30))      # a=6, c=6 -> 18+12

    def test_state_limit_exceeded_returns_feasible_solution_without_claiming_optimality(self):
        items = [lin("a", 3, 6), lin("b", 2, 6), lin("c", 2, 6)]
        groups = [CapGroup("ab", frozenset("ab"), 6), CapGroup("bc", frozenset("bc"), 6)]
        old, A.DP_STATE_LIMIT = A.DP_STATE_LIMIT, 3
        try:
            s = solve(P(12, items, groups))
        finally:
            A.DP_STATE_LIMIT = old
        self.assertIs(s.optimal, False)
        self.assertTrue(s.method.startswith("feasible_greedy"))
        self.assertTrue(any("NOT claimed" in n for n in s.notes))

    def test_negative_and_zero_marginal_value_never_funded_and_budget_not_forced(self):
        p = P(100, [lin("a", -1, 50), lin("b", 0, 50), lin("c", Fraction(1, 2), 10)])
        s = solve(p)
        self.assertEqual(s.allocations, {"c": 10})
        self.assertEqual(s.unallocated, 90)
        self.assertEqual(solve(P(10**6, [lin("a", -1, 50)])).allocations, {})

    def test_block_rules_max_blocks_and_price_over_budget(self):
        items = [blk("X", 150, 11), blk("Y", 71, 7), blk("Z", 71, 7)]
        s = solve(P(160, items, [], 1))
        self.assertEqual((s.allocations, s.unallocated), ({"X": 150}, 10))
        s2 = solve(P(160, items, [], 2))
        self.assertEqual(s2.value, 14)                                    # two cheaper blocks (142) beat one dense one
        self.assertEqual(solve(P(50, items)).allocations, {})              # no block fits: leave unallocated

    def test_bundle_block_spans_options_all_or_nothing(self):
        bundle = Block(40, Fraction(30), parts=((("a", "s"), 25), (("b", "s"), 15)))
        items = [(("a", "s"), Item(("a", "s"), Fraction(0), None, bundle)), lin(("b", "s"), 1, 15), lin(("c", "s"), Fraction(1, 2), 100)]
        groups = [CapGroup("ab", frozenset([("a", "s"), ("b", "s")]), 30)]
        s = solve(P(100, items, groups))
        self.assertNotIn(("a", "s"), s.allocations)                        # 40 > shared cap 30: the bundle cannot be booked partially
        s2 = solve(P(100, items, [CapGroup("ab", frozenset([("a", "s"), ("b", "s")]), 40)]))
        self.assertEqual(s2.allocations[("a", "s")], 25)
        self.assertEqual(s2.allocations[("b", "s")], 15)

    def test_bundle_part_cannot_exceed_the_option_cap(self):
        bundle = Block(40, Fraction(30), parts=((("a", "s"), 25), (("b", "s"), 15)))
        items = [(("a", "s"), Item(("a", "s"), Fraction(0), None, bundle)), lin(("b", "s"), 1, 10)]
        s = solve(P(100, items, [CapGroup("ab", frozenset([("a", "s"), ("b", "s")]), 40)]))
        self.assertNotIn(("a", "s"), s.allocations)                        # part b=15 > b's own cap 10

    def test_duplicate_group_ids_are_refused_not_silently_double_counted(self):
        from agent.errors import UnsupportedConstraintStructure
        g = CapGroup("same", frozenset(["a", "b"]), 60)
        with self.assertRaises(UnsupportedConstraintStructure):
            solve(P(100, [lin("a", 2, 50), lin("b", 1, 50)], [g, g]))

    def test_zero_budget_zero_caps_and_all_unfundable(self):
        self.assertEqual(solve(P(0, [lin("a", 1, 5)])).allocations, {})
        self.assertEqual(solve(P(10, [lin("a", 1, 0)])).allocations, {})
        s = solve(P(10, [lin("a", 1, 5, fundable=False)]))
        self.assertEqual((s.allocations, s.unallocated, s.unallocated_reason), ({}, 10, "no_fundable_option"))
        self.assertEqual(s.item_notes["a"]["reasons"], ["x"])

    def test_deterministic_tie_break_independent_of_insertion_order(self):
        base = [lin("b", 2, 4), lin("a", 2, 4), lin("c", 2, 4)]
        outs = set()
        for perm in ([0, 1, 2], [2, 1, 0], [1, 2, 0]):
            s = solve(P(6, [base[i] for i in perm]))
            outs.add(tuple(sorted(s.allocations.items())))
        self.assertEqual(outs, {(("a", 4), ("b", 2))})                     # equal rates: ascending key order, deterministic

    def test_explanations_record_binding_constraints_and_reasons(self):
        items = [lin("a", 2, 5), lin("b", 1, 5), lin("c", 3, 5, fundable=False)]
        s = solve(P(7, items, [CapGroup("scope", frozenset("ab"), 6)]))
        self.assertEqual(s.allocations, {"a": 5, "b": 1})
        self.assertIn("scope", s.binding)
        self.assertIn("item_cap_reached", s.item_notes["a"]["reasons"])
        self.assertIn("group_full:scope", s.item_notes["b"]["reasons"])
        self.assertEqual(s.item_notes["c"]["status"], "excluded")
        self.assertEqual(s.unallocated, 1)


class AllocationProperties(unittest.TestCase):
    def test_tightening_a_cap_never_increases_funding_beyond_it_nor_the_value(self):
        rng = random.Random(5)
        for _ in range(300):
            p = rand_problem(rng, allow_nonlaminar=False)
            if not p.groups:
                continue
            base = solve(p)
            g = rng.choice(p.groups)
            new = CapGroup(g.gid, g.members, max(0, g.limit - rng.randint(1, 4)))
            p2 = P(p.budget, p.items.items(), [new if x.gid == g.gid else x for x in p.groups], p.max_blocks)
            s2 = solve(p2)
            self.assertLessEqual(sum(s2.allocations.get(k, 0) for k in new.members), new.limit)
            self.assertLessEqual(s2.value, base.value)

    def test_more_budget_never_reduces_value_and_does_not_force_spending(self):
        rng = random.Random(6)
        for _ in range(300):
            p = rand_problem(rng, allow_nonlaminar=False)
            v1 = solve(p).value
            v2 = solve(P(p.budget + rng.randint(1, 6), p.items.items(), p.groups, p.max_blocks)).value
            self.assertGreaterEqual(v2, v1)
        useless = P(50, [lin("a", 0, 9), lin("b", -2, 9)])
        for extra in (0, 10, 1000):
            self.assertEqual(solve(P(50 + extra, useless.items.items())).allocations, {})

    def test_unfundable_options_never_receive_money(self):
        rng = random.Random(8)
        for _ in range(300):
            p = rand_problem(rng)
            s = solve(p)
            self.assertTrue(all(p.items[k].fundable for k in s.allocations))

    def test_identical_inputs_identical_outputs(self):
        rng = random.Random(9)
        for _ in range(100):
            p = rand_problem(rng)
            a, b = solve(p), solve(p)
            self.assertEqual((a.allocations, a.value, a.method), (b.allocations, b.value, b.method))

    def test_budget_reconciles_exactly(self):
        rng = random.Random(10)
        for _ in range(300):
            p = rand_problem(rng)
            s = solve(p)
            self.assertEqual(sum(s.allocations.values()) + s.unallocated, p.budget)


if __name__ == "__main__":
    unittest.main()
