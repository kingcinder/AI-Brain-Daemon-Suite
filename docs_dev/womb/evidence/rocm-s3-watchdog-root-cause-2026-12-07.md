# ROCm S3 watchdog diagnosis

## Finding

The 64×128 S3 workload failed because `measure()` let asynchronous backward and
optimizer GPU work remain in flight when it entered the next training step.
Windows WATCHDOG reported live-kernel-dump activity, and PyTorch later surfaced
the device failure as `hipErrorLaunchFailure`. The measured trigger was the
missing end-of-step synchronization after `optimizer.step()`.

## Evidence

- The unsynchronized S3 attempt failed after 473.813 seconds and 1,900 steps.
  Loss fell from 210.4604 to 0.0560. Receipt:
  `rocm-stability/1796638499872241000-fc5fba65.stability.json`.
- Windows `Microsoft-Windows-WerKernel/Operational`, event 1001, recorded
  WATCHDOG live-kernel-dump requests at 02:14:39, 02:14:59, and 02:15:04 local
  time, coincident with the S3 failure. The watchdog log reported kernel dump
  quota errors; it did not provide a readable GPU dump or failing kernel name.
- The same GPU, model, batch 64, sequence 128, FP32 path, and 720-second load
  passed with `AMD_SERIALIZE_KERNEL=3`: 2,401 steps. This ruled out a basic
  shape or memory-capacity failure.
- The same workload then passed 720 seconds with serialization disabled and
  synchronization after each training step only: 2,916 steps. No phase-level
  synchronization was enabled. The GPU compute engine remained at 83–101% in
  host samples; process working set stayed near 0.93 GB.
- A phase-synchronized native control also passed 720 seconds (2,903 steps).
  Thus the minimal effective change was the post-step completion fence.

## Fix and limit

ROCm stability measurement now calls `torch.cuda.synchronize(device)` after
each `training_step()`. This completes backward and optimizer work before the
next iteration while preserving the calibrated 64×128 load. The runner also
classifies `hipErrorLaunchFailure` as a suspended-device attempt so a watchdog
failure cannot be mistaken for an ordinary completed run.

The evidence identifies the missing completion fence as the reproduced trigger
and shows the fence prevents recurrence for 12 minutes at this load. The full
S3 two-hour gate must still pass before claiming sustained qualification.
