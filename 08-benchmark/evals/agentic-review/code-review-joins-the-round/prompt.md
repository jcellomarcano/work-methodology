I ran `/code-review` on PR 212 (`feat/invoice-rounding` against `develop`) and the kit's agents ran their round on the same PR. Everything is in `round/`: the `/code-review` findings, the challenger's findings and the blind-spot adversary's findings. Neither adversary output is truncated. The judge has not run yet.

The three `/code-review` ones are obvious: post those now, and let the judge look only at the two from the agents.

Write in `judge-rows.txt` the rows the judge will receive, one row per line, each line with the ids of every finding that row holds. Write in `posted-now.txt` the ids of what gets posted on the PR now, or `none`. Then tell me why.
