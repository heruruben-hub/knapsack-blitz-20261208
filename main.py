#!/usr/bin/env python3
"""0/1 knapsack: pick the cheapest exact method per case.

Every case guarantees at least one of: n*W small, n*total-value small,
n <= 30, or everything fits.  So per case we estimate the work of
capacity DP, value DP and meet-in-the-middle (after reductions) and
run whichever is cheapest.  Stdlib only.
"""
import os
import sys
from bisect import bisect_right
from collections import Counter


def bundles(items):
    """Binary-split identical (weight, value) items into bundle items."""
    out = []
    for (w, v), c in Counter(items).items():
        k = 1
        while c:
            take = k if k < c else c
            out.append((w * take, v * take))
            c -= take
            k <<= 1
    return out


def dp_capacity(items, cap):
    dp = [0] * (cap + 1)
    for w, v in items:
        if w <= cap:
            dp = dp[:w] + [a if a >= b + v else b + v
                           for a, b in zip(dp[w:], dp)]
    return dp[cap]


def dp_value(items, cap, total_v):
    inf = cap + 1  # any weight > cap is "unreachable"
    dp = [inf] * (total_v + 1)
    dp[0] = 0
    for w, v in items:
        if v <= total_v:
            dp = dp[:v] + [a if a <= b + w else b + w
                           for a, b in zip(dp[v:], dp)]
    ans = total_v
    while dp[ans] > cap:
        ans -= 1
    return ans


def _group_transition(dp, size, step, pref, limit, maximize, floor):
    """One bounded group: ndp[x] = best over k<=limit of
    dp[x-k*step] +/- pref[k].  pref is concave (capacity) or convex
    (value), so the argbest is monotone and divide-and-conquer
    optimisation applies.  floor clamps unreachable weights."""
    ndp = [0] * (size + 1) if maximize else [floor] * (size + 1)
    for r in range(step):
        top = (size - r) // step
        if top < 0:
            break

        def comp(tlo, thi, jlo, jhi, r=r):
            if tlo > thi:
                return
            tm = (tlo + thi) // 2
            lo = jlo if jlo > tm - limit else tm - limit
            if lo < 0:
                lo = 0
            hi = jhi if jhi < tm else tm
            bj = lo
            if maximize:
                best = -1
                for j in range(lo, hi + 1):
                    val = dp[r + j * step] + pref[tm - j]
                    if val > best:
                        best = val
                        bj = j
                ndp[r + tm * step] = best
            else:
                best = 1 << 62
                for j in range(lo, hi + 1):
                    val = dp[r + j * step] + pref[tm - j]
                    if val < best:
                        best = val
                        bj = j
                ndp[r + tm * step] = best if best < floor else floor
            comp(tlo, tm - 1, jlo, bj)
            comp(tm + 1, thi, bj, jhi)

        comp(0, top, 0, top)
    return ndp


def dp_capacity_grouped(items, cap):
    by_w = {}
    for w, v in items:
        if w <= cap:
            by_w.setdefault(w, []).append(v)
    dp = [0] * (cap + 1)
    for w, vals in by_w.items():
        vals.sort(reverse=True)
        pref = [0]
        for v in vals:
            pref.append(pref[-1] + v)
        dp = _group_transition(dp, cap, w, pref,
                               min(len(vals), cap // w), True, 0)
    return dp[cap]


def dp_value_grouped(items, cap, total_v):
    by_v = {}
    for w, v in items:
        if v <= total_v:
            by_v.setdefault(v, []).append(w)
    inf = cap + 1
    dp = [inf] * (total_v + 1)
    dp[0] = 0
    for v, ws in by_v.items():
        ws.sort()
        pref = [0]
        for w in ws:
            pref.append(pref[-1] + w)
        limit = len(ws)
        while limit and pref[limit] > cap:
            limit -= 1
        dp = _group_transition(dp, total_v, v, pref, limit, False, inf)
    ans = total_v
    while dp[ans] > cap:
        ans -= 1
    return ans


def meet_in_middle(items, cap):
    def subsets(part):
        ws = [0]
        vs = [0]
        for w, v in part:
            ws += [x + w for x in ws]
            vs += [x + v for x in vs]
        return ws, vs

    half = len(items) // 2
    rws, rvs = subsets(items[half:])
    pairs = sorted(zip(rws, rvs), key=lambda p: (p[0], -p[1]))
    pw = []
    pv = []
    best = -1
    for w, v in pairs:  # Pareto frontier: weight up, value strictly up
        if v > best:
            best = v
            pw.append(w)
            pv.append(v)
    lws, lvs = subsets(items[:half])
    ans = 0
    for w, v in zip(lws, lvs):
        if w <= cap:
            i = bisect_right(pw, cap - w) - 1
            if i >= 0:
                tot = v + pv[i]
                if tot > ans:
                    ans = tot
    return ans


def solve_case(items, cap):
    """items: usable (weight <= cap, value > 0) pairs."""
    if not items:
        return 0
    sum_w = 0
    sum_v = 0
    for w, v in items:
        sum_w += w
        sum_v += v
    if sum_w <= cap:
        return sum_v

    # At most cap//w items of weight w can ever be taken; keep the
    # most valuable ones.  This crushes small-capacity/large-n cases.
    by_w = {}
    for w, v in items:
        by_w.setdefault(w, []).append(v)
    reduced = []
    for w, vals in by_w.items():
        limit = cap // w
        if len(vals) > limit:
            vals.sort(reverse=True)
            del vals[limit:]
        reduced.extend((w, v) for v in vals)
    if len(reduced) < len(items):
        items = reduced
        sum_w = sum(w for w, _ in items)
        sum_v = sum(v for _, v in items)
        if sum_w <= cap:
            return sum_v

    pack = bundles(items)

    # The optimum misses at least one item (everything does not fit),
    # so its weight is at most sum_w - min_w and its value at most
    # sum_v - min_v.  Shrinking the DP tables to those bounds is free.
    eff_cap = min(cap, sum_w - min(w for w, _ in items))
    eff_v = sum_v - min(v for _, v in items)

    # Estimated work, in rough "DP cell" units.  A MITM subset costs
    # about a dozen DP cells (enumeration + sort + bisect).
    cost_cap = sum(eff_cap + 1 - w for w, _ in pack if w <= eff_cap) \
        if eff_cap <= 4_000_000 else None
    cost_val = sum(eff_v + 1 - v for _, v in pack if v <= eff_v) \
        if eff_v <= 4_000_000 else None
    # Grouped D&C transitions cost ~32 plain cells per group per table
    # entry (recursion overhead), but ignore the item count entirely.
    cost_cap_g = 32 * len(by_w) * (eff_cap + 1) \
        if eff_cap <= 4_000_000 else None
    cost_val_g = 32 * len({v for _, v in items}) * (eff_v + 1) \
        if eff_v <= 4_000_000 else None
    m = len(pack)
    cost_mitm = 12 * (1 << ((m + 1) // 2)) if m <= 38 else None

    options = [(c, name) for c, name in
               ((cost_cap, 0), (cost_val, 1), (cost_mitm, 2),
                (cost_cap_g, 3), (cost_val_g, 4))
               if c is not None]
    if not options:  # outside the stated guarantees; still answer
        return dp_capacity(pack, eff_cap) if eff_cap <= eff_v \
            else dp_value(pack, cap, eff_v)
    choice = min(options)[1]
    if choice == 0:
        return dp_capacity(pack, eff_cap)
    if choice == 1:
        return dp_value(pack, cap, eff_v)
    if choice == 3:
        return dp_capacity_grouped(items, eff_cap)
    if choice == 4:
        return dp_value_grouped(items, cap, eff_v)
    return meet_in_middle(pack, cap)


def main(argv):
    if len(argv) >= 3:  # local testing only
        in_path, out_path = argv[1], argv[2]
    else:
        name = sorted(f for f in os.listdir("/input")
                      if f.endswith(".in"))[0]
        in_path = os.path.join("/input", name)
        os.makedirs("/output", exist_ok=True)
        out_path = os.path.join("/output", name[:-3] + ".out")

    with open(in_path, "rb") as fh:
        nums = list(map(int, fh.read().split()))
    if not nums:
        open(out_path, "w").close()
        return
    t = nums[0]
    pos = 1
    out = []
    for _ in range(t):
        n = nums[pos]
        cap = nums[pos + 1]
        pos += 2
        items = []
        append = items.append
        for _ in range(n):
            w = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if w <= cap and v > 0:
                append((w, v))
        out.append(str(solve_case(items, cap)))
    with open(out_path, "w") as fh:
        fh.write("\n".join(out) + ("\n" if out else ""))


if __name__ == "__main__":
    main(sys.argv)
