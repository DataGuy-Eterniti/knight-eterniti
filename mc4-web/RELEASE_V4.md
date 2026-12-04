# V4 grader-compatible release

This corrective release follows the organizer's explicit MC4 reevaluation instructions. It preserves earlier submissions and does not claim that the cause of the official 0/10 has been established.

## Changes

- Exact official default `/app/output/<find-id>_output.json`, independent of `WEB_OUTPUT` or current directory. Valid grader IDs remain unchanged. Local `--output-dir` remains available for diagnostics.
- Atomically initialize an empty answer before importing retrieval dependencies or making requests. Final output replaces it atomically and is readable by the grader. Runtime exceptions during retrieval preserve a valid empty answer rather than a missing result. The output filesystem must still be writable.
- Official mode does not consume stale legacy corpus state. The supplied origin is allowed on a private fixture network (V3 fix); link-local/metadata and unrelated private origins remain blocked by default.
- Deterministic retrieval is attempted first; the resident Qwen server is used for unresolved questions when available. This avoids delaying easy answers with GPU startup. The accuracy impact on unseen tasks is unknown.
- Explicitly clear inherited Docker ENTRYPOINT; preserve required AMD base and model. Runtime test uses exact grader invocation with no entrypoint overrides.
- Build into local Docker engine on the hosted runner. Execute ten fresh containers on a separate synthetic HTTP fixture network, inspect exit codes and copy the actual output directory. Publish only after all ten cases pass. Check public tag and digest via anonymous manifest requests after push. Save the runtime test report as an Actions artifact.

## Validation scope

28 local regression tests passed. Ten original host-level synthetic HTTP fixtures passed with the exact `/app/app.py` command, default `/app/output` directory and a conflicting `WEB_OUTPUT` environment value. A deliberate import failure also produced valid empty JSON. No Docker or AMD GPU is available in the authoring environment; the new hosted Docker test and registry checks are pending. Earlier AMD ROCm 7.2 GPU smoke test does not prove V4 container GPU compatibility. The official hidden test set, timeout and grader logs remain unavailable. Do not conflate these synthetic checks with competition scores.

## Release instructions

Review patch and push only on human approval. Manually run `mc4-fast-build.yml`. Do not submit the V4 tag unless the workflow completes successfully, including `10/10 FRESH-CONTAINER CONTRACT FIXTURES PASS` and `PUBLIC MANIFEST CHECK PASS`. The run report is available as `mc4-v4-runtime-report`. No new GPU or paid infrastructure is required for the planned CPU gate; confirm available Actions allowance before launching. If local image loading fails for storage reasons, stop and inspect runner logs rather than blindly rerunning.

The actual organizer score may still be zero if the hidden tasks are unsupported, timeout or rely on network/browser conditions outside these checks. Ask organizers for per-task errors and the exact prior image reference/digest they evaluated. Keep prior image tags and reports intact.
