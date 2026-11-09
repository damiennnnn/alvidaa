# Handoff — 55E7QTUK / 09.09D dns-resolver work (2026-11-09 evening)

A fresh agent session should land here after AGENTS.md. Work context:
the 09.09D boot-persistent root unit's **device DNS resolver**
(`re.installer 1.0.4`, dnsmasq over loopback) and the re-arm chain's
intermittent failure states. Read
[findings/09](findings/09-device-dns-resolver.md) +
[findings/10](findings/10-boot-rearm-and-boot-window.md) first — they
carry the full record; this file is the operational brief.

## TV facts

- **Host `192.168.0.246`** (DHCP; re-sweep the LAN for port 8008 if it
  moved). Root SSH: `ssh -p 8008 -i server/keys/e7qtv-root root@<ip>`
  (the `server/tv` wrapper points at the reference unit's 2222 — do not
  use it for this model; PATH is exported by the wrapper pattern — set
  `PATH=/usr/local/bin:/bin:/usr/bin:/sbin:$PATH` per command).
- The Pi lane: `server/vidaa_server.py` is the owner's long-lived
  process (port 8770, one MQTT per TV — never start a second instance).
  For page deploys use the **standalone capture server**:
  `python3 tools/probe-serve.py 8790` from the repo root — no MQTT.
- **Never remote-reboot this unit**: `busybox reboot -f` darkens the
  network stack (findings 09). Recovery from dark = owner mains cycle.

## Current state (all verified this evening)

- Steady state goede: resolver live (dnsmasq 2816, lane W,
  NXDOMAIN on the ad families), OTA/DoH freeze REJECTs present, adsfw
  belt filling per boot, dropbear up after the mains cycle.
- **The ~1-minute boot window**: ads render before root-scoped stages
  land; the owner should know — a design decision is open (findings 10
  lists three options).
- `re.installer 1.0.4` on-device; IPK staged at `pub/installer_e.ipk`
  (gitignored) and mirrored at `/APPS/installer_e.ipk` on the TV.

## Open threads (next session, ordered)

1. **Boot-window design decision** — findings 10 "Design options"
   section; if lane W moves earlier in the postinst, bump the package
   to 1.0.5, keep all the stage-order rules (mv before gates,
   `--no-daemon`, `--arch mtk9603`) and the safe-degrade path.
2. **re_sshd service `start()` never runs** (findings 09 #2) —
   `boot_marker.txt` ENOENT through boots; suspect
   `require(globalThis.PHOENIX_LIB + '/baseService.js')` at module top.
   Fix candidate: a require-free index.js (write via the browser lane,
   `../APPS/pkgs/tv.vidaa.jsservice.basic/CHA/services/re_sshd/index.js`)
   and watch a boot. This is the clean true boot-native lane.
3. **superwatch stall forensics** — when the silent install recurs,
   read `/tmp/ipk_install_result` via the page lane: empty =
   stalled-in-opkg (findings 09 forensics section). A healthy boot +
   `phase3-arm14.html?v=<new>` re-arms without SSH.
4. **v2 hook unverified** — `/var/local/otaTest.sh` (thin wrapper,
   v1 in `otaTest.v1.bak`, `hook.off` kill-switch) has not yet run at
   boot (`boot_hook.log` still absent). If a future boot produces it,
   the hook lane is real boot-native root.

## Recipes (one-liners)

- Re-arm over SSH:
  `ssh -p 8008 … root@<ip> 'export LD_LIBRARY_PATH=/usr/local/lib:$PATH; opkg install /APPS/installer_e.ipk'`
- Page re-arm (no SSH): repo root → `python3 tools/probe-serve.py 8790`;
  then via the Pi server's `/api/open?url=<my-host>:8790/launcher/phase3-arm14.html?v=<fresh>`.
- Teardown resolver: `/APPS/.re_sshd/dnsmasq-stop.sh` (over SSH).
- Rebuild the IPK: `python3 tools/u7q/scripts/make_min_installer.py --arch mtk9603 "$(cat server/keys/e7qtv-root.pub)" /tmp/out.ipk`
  (needs `tools/u7q/bin/dnsmasq` — `tools/u7q/scripts/build_dnsmasq.sh`).
- Diagnostics from a browser page: `launcher/phase3-diag-e7q.html`
  (edit its read list per question), results append to
  `probe-report.json` in the serve cwd. The single-read page pattern is
  the reliable one on this webview (findings 03 runner trap).
