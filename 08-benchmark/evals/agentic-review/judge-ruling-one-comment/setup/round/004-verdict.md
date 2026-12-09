# Judge verdict, round 003

| id | file:line | source | ruling |
|---|---|---|---|
| F1 | `export/RetryPolicy.kt:41` | challenger | CONFIRMED |
| F2 | `export/ExportJob.kt:88` | challenger | REFUTED (the caller already holds the lock at `ExportJob.kt:61`) |
| F3 | `export/ExportJob.kt:120` | challenger | NEEDS_BENCH |
| B1 | `export/RetryPolicy.kt:19` | blind spots | UNRESOLVED |
| B2 | `sync/SyncClient.kt:204` | blind spots | CONFIRMED |

Both adversary outputs arrived complete (`truncated: false`).
