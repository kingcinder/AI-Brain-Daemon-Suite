# Hippocampus: Process Recent Conversation

You've been triggered to run memory encoding. Do this now:

## Step 1: Recall Recent Conversation
Think back to what happened in this session. What topics were discussed? What was shared?

## Step 2: Read Current Index
```
Read memory/index.json
```

## Step 3: Identify New Memories
For each significant thing from the conversation:
- Is it worth remembering? (See importance criteria in ARCHITECTURE.md)
- What domain? (user/self/relationship/world)
- Does it already exist in the index?

## Step 4: Prepare summaries

Run `encode-pipeline.sh --no-spawn` once, then use `summarize-pending.sh` to claim eligible signals. Use only the supplied IDs. Follow the emitted JSON format. If any input is truncated, retain the claim for review.

## Step 5: Commit through the owner

Use the pending IDs and token from `summarize-pending.sh`. Submit summaries and explicit skips through `summarize-pending.sh --commit` on standard input. The encoding pipeline handles reinforcement. Do not apply it twice. Never write a complete index or delete the queue. If an operation is unavailable, report the pending work.

## Step 6: Report
Report the committed changes and unresolved claims.
