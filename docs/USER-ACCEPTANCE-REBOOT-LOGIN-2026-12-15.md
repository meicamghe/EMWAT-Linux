# EMWAT Linux — clean reboot/login acceptance addendum

**Date:** 2026-12-15  
**Branch:** `fix/installer-user-manager-readiness-20261213`  
**Scope:** user-reported target-machine acceptance only.

## U-01 — bridge startup readiness after full restart

The user reports a complete Ubuntu restart followed by login, then confirms all three checks passed without manually starting or restarting the bridge:

- `systemctl --user is-active emwat-linux-bridge.service` → `active`
- `curl -i --max-time 5 http://127.0.0.1:1984/healthz` → HTTP `200`, body `{"status":"ok"}`
- `curl -i --max-time 5 'http://127.0.0.1:1984/?heartbeat'` → HTTP `200`, body `TickTack`

The user had previously confirmed `systemctl --user is-enabled emwat-linux-bridge.service` → `enabled`.

**Acceptance result:** clean reboot/login readiness and both HTTP probes are now user-verified for this target session. This closes the reboot/startup portion of U-01, but U-01 remains open overall until a real Almas request succeeds through the bridge after reboot.

## Boundaries

- This is user-reported live target evidence, not an independently executed test by CI.
- No runtime code was changed by this report.
- No PR was merged and no release/package approval is implied.
- Continue to preserve loopback-only binding and parent-origin validation.
