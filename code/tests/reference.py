"""Independent reference allocator: exhaustive enumeration with its own feasibility code. Imports only the plain
Problem/Item/Block/CapGroup *data classes* from agent.allocate; it never calls agent.allocate.solve."""
import itertools
from fractions import Fraction


def brute_force(problem):
    keys = sorted(problem.items)
    choices = []
    for k in keys:
        it = problem.items[k]
        if not it.fundable:
            choices.append([0]); continue
        if it.block is not None:
            choices.append([0, it.block.price] if it.block.value > 0 else [0]); continue
        choices.append(list(range((it.cap or 0) + 1)) if it.rate > 0 and it.cap else [0])
    best_v, best_plan = Fraction(-1), None
    for plan in itertools.product(*choices):
        a = dict(zip(keys, plan))
        if sum(plan) > problem.budget:
            continue
        if any(sum(a[k] for k in g.members) > g.limit for g in problem.groups):
            continue
        nb = sum(1 for k in keys if problem.items[k].block is not None and a[k] > 0)
        if problem.max_blocks is not None and nb > problem.max_blocks:
            continue
        v = sum((problem.items[k].block.value if problem.items[k].block is not None else problem.items[k].rate * a[k]) for k in keys if a[k] > 0)
        if v > best_v or (v == best_v and sum(plan) < sum(best_plan)):
            best_v, best_plan = v, plan
    return best_v, dict(zip(keys, best_plan))
