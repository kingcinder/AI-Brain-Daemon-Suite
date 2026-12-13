# E1 GitHub replica follow-up — 2026-12-08

## Live target

Fresh read-only measurement used `ssh juno` and absolute path `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`. It remained at 745 records, 244,078 bytes, SHA-256 `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6`, mtime `2026-12-08T21:29:33.324489Z`, head entry hash `e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3`.

## GitHub MCP surface inventory

Callable GitHub tools relevant to Git object/ref work: `github_search_branches` (branch name lookup), `github_fetch_commit` (commit metadata; returned no tree SHA), `github_fetch` (REST fetch, including Git commits and trees), `github_fetch_file` (path/ref content and blob SHA), `github_create_blob`, `github_create_tree`, `github_create_commit`, `github_update_ref` (supports `expected_sha` and `force`), and `github_update_file` (contents API, unguarded by branch expected head; not used). Also available: `github_fetch_blob`, `github_create_branch`, and `github_compare_commits`. No required guarded sequence call was missing.

The replica repo `kingcinder/womb-ledger` exposed `main`; branch file fetch measured 741 LF records, 242,730 bytes, SHA-256 `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`, blob `9360c79b714a050c98a29a7bead503a60dbe5d1b`. Main head was `b8a694f9fd46bdc349ac39b0aa0037f24b90a9b7`. REST commit fetch exposed root tree `916360d0a75b226862af3d7a4742257de9daaca3`; tree fetch confirmed the existing README, registry, and ledger entries.

## Guarded replica resync

Used the proven sequence:

1. Looked up `main` and its head `b8a694f9fd46bdc349ac39b0aa0037f24b90a9b7`, then fetched root tree `916360d0a75b226862af3d7a4742257de9daaca3`.
2. Created blob `df6047f5dc87636b74d8e679b334b8f70a18d4c2` from the read-only live bytes (base64 transfer).
3. Created replacement tree `a597ddab4e60fb217fc3434cc4d19fca4a32bef6` rooted at the looked-up tree, replacing only `womb-ledger.jsonl`.
4. Created commit `0d7dcd6c2a1684e991cecb7f70f1791350c8d266`, parent `b8a694f9fd46bdc349ac39b0aa0037f24b90a9b7`.
5. Updated `main` with `expected_sha=b8a694f9fd46bdc349ac39b0aa0037f24b90a9b7`, `force=false`; GitHub returned success.

Branch-ref fetch-back returned blob `df6047f5dc87636b74d8e679b334b8f70a18d4c2`. The created blob is the Git SHA for fetched bytes. Its source bytes came from the live file; the live measurement is 745 / 244,078 / SHA-256 `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6`. (The base64 fetch response inflated to 330,864 characters; that is transport encoding, not file size.)

## Four-replica status

The three SSH replicas were verified at 745 / 244,078 / target SHA in the preceding resync evidence, and GitHub main now points to the newly created target blob. E1 is current at 745. This stream did not rerun the separate T10 drill; its PASS remains scoped to the 741-record refusal drill. No 745-record T10 PASS is claimed. T10's separate 745 rerun remains pending. No birth step ran. Live ledger remained read-only.

## S73 stream publication check

Stream branch `stream/2026-12-08-s2-e1-sync` resolves to `aeb30927b4ef28b337faf4a6c929ae062626edd7`. Its recursive tree contains no `docs_dev/womb/evidence/s73-github-replica-745-2026-12-08.md` path, so S73 receipt presence is **not confirmed; observed absent** at that commit. Local S73 receipt file is also absent. Therefore no local S73 blob SHA exists to compare. Prior S73 message says publication was unconfirmed; the branch check supports that status.

## Publication guard

S74 receipt plus map correction are committed locally in `ec72518d17aa4067fef06a65a2f36d4076983c33`, not yet published. This follow-up and map updates are being committed before guarded publication. All stream publication uses branch lookup, expected-head guard, and `force=false`; no contents/file update API will be used.
## Stream publication interruption

Attempted guarded publication commit `052f1958893b4031af6852bd5d0c31ab49e374a5` from expected stream head `aeb30927b4ef28b337faf4a6c929ae062626edd7`, with `force=false`. MCP returned `GithubGraphQLAPIError: Something went wrong` at `2026-12-08T21:54:47Z`. Ref fetch then showed branch head `10e845c6d2c3aeeee8a9deef036960e69c339e7f`, a pre-existing T10 741 commit, not the attempted commit. Its tree still lacks both E1 GitHub receipts; no publication is confirmed. Do not retry against the previous expected SHA. Reconcile current stream state and update this receipt before any new guarded attempt.

