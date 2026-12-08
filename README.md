# Knapsack Blitz: Cheapest Exact Method Wins

[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/heruruben-hub/knapsack-blitz-20261208/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/heruruben-hub/knapsack-blitz-20261208/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in pure-stdlib Python. It reads the single
`/input/<id>.in` file and writes answers to `/output/<id>.out`.

## Method

Each case guarantees at least one cheap route: small `n*W`, small
`n*total-value`, `n <= 30`, or everything fits. The solver therefore
estimates the work of capacity DP, value DP, and meet-in-the-middle
per case and runs the cheapest exact method. Before that it drops
unusable items, caps each weight class at `W // weight` most valuable
items (more can never be taken), binary-splits identical items into
bundles, and shrinks DP tables using the fact that the optimum misses
at least one item. When few distinct weights or values repeat across
many items, grouped divide-and-conquer DP transitions (valid because
the per-group prefix sums are concave/convex) replace the per-item
loops. Parsing is a single `map(int, data.split())`, and plain DP rows
are updated with list comprehensions.

Built for make.fun — join via https://make.fun/r/kh6903y0
