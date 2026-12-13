# S86 conformance-audit-6 publication receipt — 2026-12-08

## Published artifacts

Remote repository: `kingcinder/AI-Brain-Daemon-Suite`  
Branch: `stream/2026-12-08-s23-conformance`

Fresh branch lookup used `mcp__codex_apps__github_search_branches` with `{owner:"kingcinder",repo_name:"AI-Brain-Daemon-Suite",query:"stream/2026-12-08-s23-conformance",page_size:100}`. The matching branch was then read with `mcp__codex_apps__github_fetch` at `https://api.github.com/repos/kingcinder/AI-Brain-Daemon-Suite/git/ref/heads/stream/2026-12-08-s23-conformance`; returned head: `c5e13bc7d727296a315c83175295bac7999490ca`.

Base tree came from a fresh MCP read of that remote commit object, not a local Git object: `mcp__codex_apps__github_fetch({url:"https://api.github.com/repos/kingcinder/AI-Brain-Daemon-Suite/git/commits/c5e13bc7d727296a315c83175295bac7999490ca"})`. Returned tree SHA: `441c9fe4be2faf1c1278372eaabe40f93fd0603b`. The dedicated `github_fetch_commit` metadata tool was also inspected; it did not expose the tree SHA, so the Git Data commit-object endpoint above supplied it.

Created blobs with `mcp__codex_apps__github_create_blob` (encoding `base64`) and built the tree with `mcp__codex_apps__github_create_tree`, base tree `441c9fe4be2faf1c1278372eaabe40f93fd0603b`. Returned tree: `8563711d93c32221565b25b12f09cc79bf77e844`.

Created commit `3b93a2e663c7397909cbe4a09918ab4e5f05325e` with `mcp__codex_apps__github_create_commit`, parent `c5e13bc7d727296a315c83175295bac7999490ca`, message `docs: publish S86 conformance audit`. Updated the branch with `mcp__codex_apps__github_update_ref`, expected SHA `c5e13bc7d727296a315c83175295bac7999490ca`, new SHA `3b93a2e663c7397909cbe4a09918ab4e5f05325e`, `force:false`; result `success:true`.

| File | Local SHA-256 | Git blob SHA | Fetch-back |
| --- | --- | --- | --- |
| `docs_dev/womb/evidence/conformance-audit-6-2026-12-08.md` | `4a53457335d6acc6474a277aec737f9759239e3d1d4d2352ddf1e39d90861ed7` | `a3f0a84d797e688ee9d27e277a6f07ea36c6b96f` | Fetched by branch ref; blob SHA matched; UTF-8 text matched local content after LF normalization. |
| `docs_dev/womb/evidence/t1-t21-acceptance-map.md` | `40cc03369b8df8d957e99e3c90aab38eb0cb9fb309e9126d4337b8f7456330fb` | `6ffc8604452edddd951c499fb8401863abecc3b2` | Fetched by branch ref; blob SHA matched; UTF-8 text matched local content after LF normalization. |

S86's receipt lines describing the S82 manifest as LOCAL-ONLY are superseded by S85 publication: remote head `a8693ea`, 14 shards covering rows 1–526,523, recomposition SHA-256 `503bc10cfe10fd3c317214eda75ce9d34ee24cec1d570541960aec9b81a700e4`, verified. S86's audit remains as of 15:06:17 PST, before S85 published at 15:10:11 PST. Neither S86 receipt nor acceptance map was edited post-hoc; this note records the supersession.

## Publication receipt publication

This receipt was committed locally as `b2f17eaf7bee063d9291387640d052d08ea92303`. Fresh branch lookup found remote head `3b93a2e663c7397909cbe4a09918ab4e5f05325e`; its tree was read from the Git Data commit object as `8563711d93c32221565b25b12f09cc79bf77e844`. The receipt blob SHA was `8ecc4defbb70b13f6a38ab5b21ddc76c61364acc`; tree `ce43302eba99a69fdec770188de62e3bbe3f51a6`; commit `726f7932322e70c8bc95b764c005bb6b15791f5d`. `mcp__codex_apps__github_update_ref` used expected SHA `3b93a2e663c7397909cbe4a09918ab4e5f05325e` and `force:false`; result `success:true`. Fetch-back by branch ref returned the same blob SHA and content matched after LF normalization. This detail-complete receipt revision is published in a follow-on guarded commit.