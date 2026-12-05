# Base model completion — Qwen2.5-7B-Instruct on codypc

Date: 2026-12-02 (PST). Machine: codypc, Ghost Spectre Windows install.
Identity verified on every connection (route 1): hostname `DESKTOP-B6NEHFT`,
user `cody`, CPU `AMD Ryzen 7 3700X 8-Core Processor`.

## Result

Complete, loadable model directory:

    I:\AI\MODELS\Qwen2.5-7B-Instruct\

Location follows the box's existing convention — models live under
`I:\AI\MODELS` (GGUF files flat, one existing subdir model) — instead of the
suggested `I:\models`, which does not exist on this box. No pre-existing
HF-format Qwen2.5-7B-Instruct directory or config.json existed anywhere
under `I:\AI` before this work.

Directory total: 16,072,091,758 bytes (14 files). I: free after: 32,024,002,560 bytes.

## Weight shards (4) — SHA-256 verified against birth-run.sh pins

The verified originals in `I:\Downloads` were **copied, not moved**: the
womb birth-run.sh evidence probe hardcodes `I:\Downloads` as the base path
for BASE_SHARDS / BASE_BYTES / BASE_HASH_OK, so moving them would have
broken pre-flight. The Downloads originals are untouched (sizes re-verified
after the copy). Hashes were computed on codypc, written to
`C:\Users\cody\womb\basecopy-status.txt`, and read back from that file
(file-based readback; long-session stdout hashes are not trusted).

| shard | bytes | SHA-256 | pin |
|---|---|---|---|
| model-00001-of-00004.safetensors | 4,976,698,672 | D5C75BC7EA16C12EAEC7EF67AF3D651B60D70F45FEFC744D705E15D8313D12F8 | MATCH |
| model-00002-of-00004.safetensors | 4,999,802,720 | 3D435BE99F5C461AB14A44B677C6598D555E1C7F3BA89EE08F8B783ABF579695 | MATCH |
| model-00003-of-00004.safetensors | 4,915,916,176 | 4F0CA72802935151404F56B66C4444301139B6FC421C7FCF07D09E662844C53A | MATCH |
| model-00004-of-00004.safetensors | 1,168,138,808 | 31D37E1B820B2521151AE6551AB18B1CF4FFD239D9AE0A17D718CFCD11EC32F2 | MATCH |

Shard total: 16,060,556,376 bytes. The shards were never re-downloaded.

## Non-weight files (10) — from HuggingFace Qwen/Qwen2.5-7B-Instruct

Source: `https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/resolve/main/<file>`
(repo file list confirmed via the HF API; the repo carries **no**
special_tokens_map.json). Downloaded on this VM, transferred to codypc via
SFTP (staged under `C:\Users\cody\womb\qwen-staging`, placed by PowerShell,
staging removed afterward), SHA-256 of each placed file verified equal to
the downloaded file.

| file | bytes | SHA-256 |
|---|---|---|
| config.json | 663 | 7463bb0ea78315365e6c6b74de4e73bbcc8359dfb0c5a737584e077d42c0b03c |
| generation_config.json | 243 | 3a8f9087e486054c8a4a08dae2e5a3ba62e23da212b5b8c08bc42cb983c3459f |
| tokenizer.json | 7,031,645 | c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539 |
| tokenizer_config.json | 7,305 | 5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583 |
| vocab.json | 2,776,833 | ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910 |
| merges.txt | 1,671,839 | 599bab54075088774b1733fde865d5bd747cbcc7a547c5bc12610e874e26f5e3 |
| model.safetensors.index.json | 27,752 | 624bf7c47cd12468fdc16e38a47cf4f19e0415b859a223ba3c027eed2f0e1028 |
| README.md | 6,240 | f366f33bbf6bcadbb7d87f0a21a7b65584a56b8d58b0743c77c88bee625b93a6 |
| LICENSE | 11,343 | 832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e |
| .gitattributes | 1,519 | 11ad7efa24975ee4b0c3c3a38ed18737f0658a5f75a0a96787b576a78a023361 |

## Sanity checks

- `model.safetensors.index.json` references exactly the 4 shard filenames
  present (verified locally and re-parsed on codypc). Index
  `metadata.total_size` = 15,231,233,024 (sum of tensor bytes; less than
  file bytes by safetensors headers, as expected).
- `config.json` parses (locally and on codypc): architectures
  `["Qwen2ForCausalLM"]`, `vocab_size` **152064**, hidden_size 3584,
  num_hidden_layers 28, torch_dtype bfloat16.
- `tokenizer_config.json` parses; `tokenizer.json` parses, BPE vocab has
  151,643 entries.

## Discrepancy note (stated plainly)

The task brief's sanity figure "vocab 151936" does not match the official
config: the published `config.json` for Qwen/Qwen2.5-7B-Instruct declares
`vocab_size: 152064`. (151936 was the embedding-row count an earlier stream
reported from a shard header.) The files placed are the official ones,
hash-listed above; the config as published is what a loader will read.

## Notes

- First detached-launch attempt of the copy job died silently (no status
  file, process gone). The copy+hash was re-run synchronously through
  codypc-exec with a raised timeout (795 s under backfill disk load) and
  completed; results read back from the on-PC status file.
- No other processes were touched; the Hype-Coin backfill was left alone.
