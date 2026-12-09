# Challenger findings (truncated: false)

- C1 BROKEN `billing/Rounding.kt:33`: the tax line is rounded before and after the sum, so totals drift by one cent.
