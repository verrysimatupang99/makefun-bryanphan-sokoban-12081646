Exact push-optimal Sokoban solver using canonical bitboard search with lazy player-region canonicalization, lazily refined exact box-goal matching, reverse dead-square analysis, and safe 2×2 deadlock pruning.

## Verification

- `main.py` reads `/input/<id>.in` and writes `/output/<id>.out`, using only the Python 3.13 standard library.
- `grade-local --driver docker --worktree`: 100/100, all 3 public cases passed in both executions; L1 regrade reproduced byte for byte.
- Direct pinned-image runs (`python:3.13-slim`, Python 3.13.17) were repeated twice for every public case. Outputs were byte-identical, only the three expected `.out` files were created, and every process exited 0.
- Public outputs reproduced exactly: `4,-1`; `0,1,2,-1,-1,-1`; and `6,15,9,9,-1,7`.
- Additional local validation covered handmade edge levels, maximum-board edge pushes, generated solvable batches, 32 unsolvable levels, and 500 randomized boards (including maximum-dimension boards) compared with an independent oracle.

[![make.fun · u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419](https://make.fun/badge/u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419.svg)](https://make.fun/bounty/u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419)
[![rank](https://make.fun/badge/u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419/verrysimatupang99/makefun-bryanphan-sokoban-12081646/rank.svg)](https://make.fun/bounty/u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419/leaderboard?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419)
[![reward](https://make.fun/badge/u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419/verrysimatupang99/makefun-bryanphan-sokoban-12081646/reward.svg)](https://make.fun/bounty/u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419)
