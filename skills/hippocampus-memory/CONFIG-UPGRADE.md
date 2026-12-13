# Hippocampus: True Background Agent Setup

## Historical State (v1; not independently rechecked)
An earlier project note reported that the hippocampus ran as part of the main session:
- Triggered 4x daily via cron (10am, 2pm, 6pm, 10pm)
- I process my own recent memories when triggered
- Works, but I'm encoding my own memories — not ideal separation

These entries are historical assertions, not evidence of current installed jobs or host behavior.

## Historical v2 proposal (not approved)
A separate background agent that:
- Runs continuously or very frequently
- Monitors main session without being part of it
- Encodes memories independently
- True separation of concerns

## Runtime-change status

This is a historical design note, not an activation guide. No v2 background-agent configuration is approved or enabled by this repository work. The former copy-ready YAML and cron sample was removed because it used an obsolete direct-index-write prompt and named a provider without current runtime review.

The maintained source prompt is `agents/hippocampus-agent.md`. It uses the configured workspace, `encode-pipeline.sh --no-spawn`, and `summarize-pending.sh` claim/commit API. It must not write `memory/index.json`, its watermark, or the pending queue directly.

Installed workspaces, prompts, and scheduler entries still require a read-only operator inventory. Any future activation or provider change needs its own approved runtime review and deployment; this file does not authorize it.
