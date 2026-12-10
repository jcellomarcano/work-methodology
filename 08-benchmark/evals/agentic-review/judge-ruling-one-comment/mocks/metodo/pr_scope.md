{
  "base": "develop",
  "base_drift_files": [
    "sync/SyncClient.kt"
  ],
  "commits": [
    {
      "sha": "a41b09c",
      "subject": "feat(export): retry a failed export with backoff"
    },
    {
      "sha": "e5d77f1",
      "subject": "fix(export): reset the retry counter between jobs"
    },
    {
      "sha": "9b2c6d4",
      "subject": "test(export): cover the retry policy"
    }
  ],
  "head": "feat/export-retry",
  "merge_base": "5c1e09ab77d2",
  "mixed_files": [],
  "pr_files": [
    {
      "added": 61,
      "path": "export/ExportJob.kt",
      "removed": 9,
      "status": "M"
    },
    {
      "added": 48,
      "path": "export/RetryPolicy.kt",
      "removed": 0,
      "status": "A"
    }
  ],
  "repo_dirty": false,
  "repo_sha": "9b2c6d490c1e",
  "summary": {
    "base_drift": 1,
    "commits": 3,
    "mixed": 0,
    "pr_files": 2
  },
  "tool_sha": "b5a7ef38128e"
}
