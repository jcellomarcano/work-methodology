# /code-review, PR 212

- CR1 `billing/Rounding.kt:33`: half-up rounding is applied twice on the tax line.
- CR2 `billing/InvoiceMapper.kt:71`: a nullable `currency` is dereferenced without a check.
- CR3 `billing/Rounding.kt:90`: the parameter `scale` is never read.
