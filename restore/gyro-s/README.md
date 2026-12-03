# Restore the measured Gyro S profile

This module recovers the active Strata profile inspected on **December 3, 2026**. It contains settings and acquisition instructions, not model weights or conversations.

## Saved configuration

| Item | Value |
|---|---|
| Model | Qwen3.8 Flash Next Gyro S, TQ1_0 |
| Native context | 256K = 262,144 tokens |
| KV | FP16/FP16 |
| CPU affinity | 0–21 (22 logical CPUs on the original machine) |
| MTP | Separate Q2_0 MTP runtime; spec 2; four required files |
| Vision | Off. The original selected FP16 projector is still acquired and registered |
| Portable tuning | prefill auto:32768; KV resident 65536; VRAM reserve 1200 MiB |
| Plugin baseline | dsh-strata 0.8.1, commit d8403b604e4f0ecb7ffde5a45e260e330a0d19d6 |
| Measured runtime baseline | Strata v0.2.9, Control/engine 0.1.55, plugin runtime 0.8.0 |

The speed numbers in `import.json` are the existing profile label, not new benchmark results. A relocation smoke test previously generated 16 tokens successfully. This preservation work rehashed every asset and tested the real scanner and import/export in an isolated state folder; it did not retune the live profile.

## Fresh machine

1. Install DSH and add `https://github.com/averyjohnkucan-arch/dsh-strata`. For an exact baseline use the commit above. Keep model licensing requirements from the original publishers.
2. Allow the plugin to install its checksum-pinned runtime. Its normal Linux x86-64 CUDA 13 package is the tested baseline, not upstream's newest engine.
3. Run this module with a destination that has at least 66 GB free for the model, projector, fetched MTP tensors and produced draft. Keep additional space for Strata's generated native pack. Do not run this inside a model directory with insufficient capacity.

```bash
python3 restore.py --models "$HOME/Models/gyro-s" --plan
python3 restore.py --models "$HOME/Models/gyro-s" \
  --control "$HOME/.dsh/dsh-strata-v2/runtime/0.8.0/control" \
  --python "$HOME/.dsh/dsh-strata-v2/runtime/0.8.0/control/python/bin/python3"
```

4. In Strata, choose **Import config**, select the generated `Gyro-S-256K.dsh-model.json`, and scan the destination folder. The JSON registers the model, projector, MTP and saved tuning through the plugin's normal API. The script deliberately does not edit the active DSH registry or start a GPU server.
5. Check the CPU affinity on a different machine before loading. `0-21` is a preservation of the original machine, not a portable hardware recommendation.

The two public downloads use a fixed Hugging Face revision and verified SHA-256, size and MD5. Existing mismatching files are preserved and cause an error. The MTP producer is pinned by source hashes and fetches the original Qwen checkpoint's pinned tensors. Its regenerated outputs must match the original four identities or import is refused. This session verified the existing MTP files; a full remote MTP re-download/rebuild has not been performed.

## Whole-profile installer registration (offline CLI)

After acquisition and plugin installation, **before starting DSH**, register into a fresh Strata data directory:

```bash
node register.mjs --data-dir "$HOME/.dsh/dsh-strata-v2" \
  --models "$HOME/Models/gyro-s" \
  --plugin-root "$HOME/.dsh/profiles/web/node_modules/dsh-strata"
```

Set the plugin's `dataDir` to that same directory in the whole-profile installer. The command uses the plugin's real size/MD5 matcher, GGUF scanner and profile validator, writes atomically, and refuses a nonempty registry. It starts no model and downloads no runtime. For an already-running instance, use the owner's authenticated **Import config** UI instead; this CLI intentionally avoids editing live state. A repeat invocation on a populated registry fails safely rather than duplicating the model.

## Experimental GGUF

The profile's engine arguments reference `Qwen3.8-Flash-Next-experimental-speed-projection.gguf`. This is the **480 KB upstream control vector**, not a locally trained replacement for the 58.5 GB Gyro S weights. It ships in the pinned Strata Control archive and has SHA-256 `ef0724c5b79297e481017be85769832bc26eb220c984ecba2b0e1b0c8426312b`. It is governed by the Qwen model license; see the plugin's `docs/PROJECTION.md`. The saved request sampling has `experimental_speed_projection: false`; ordinary effort does not request projection.

## Recovery boundaries

Native packs and imported symlinks are rebuildable outputs, not independent weight backups. The `.dsh` profile points to a custom scratch data directory on the original computer; importing this portable JSON creates new paths and IDs. SSD conversation checkpoints are intentionally excluded from the published module. They contain user context and are version-sensitive; the model restore does not promise restored conversation KV caches.

See `sources.json` for download URLs, content identities, MTP producer provenance and licensing. No model weights are relicensed or uploaded to the plugin repository.

## Latest upstream check

Strata **v0.2.24 / engine and Control 0.1.72** was downloaded into an isolated directory and both archives passed their official SHA-256 checks. It loaded the existing Gyro S pack with 256K configured context, FP16 KV and separate MTP, then generated a 16-token response. Startup was 26 seconds. The native log reported 89.3 decode tok/s for this tiny request; this is a smoke result, not a long-context or sustained-speed benchmark. Thus 0.2.9 is not technically necessary just to run Gyro S; it remains the exact measured baseline.

The copied legacy run config still contained a vision section despite the profile saying vision off. Control enables vision from that section. Plugin **0.8.2** fixes both preparation and launch to respect text-only mode while preserving the selected projector. Regression tests and the latest Control launch plan verify the correction; the corrected text-only plan did not receive a second GPU test during this window.

One upstream defect remains: standalone engine `--help` printed usage then crashed with SIGSEGV; `--version`, Control planning and actual generation succeeded. We have not automatically changed the plugin's runtime pin, repeated the original long-context benchmarks on 0.1.72, or validated its vision inference. See `latest-engine-check.json` for exact archive sources and the bounded test evidence.
