# Handoff — 55E7QTUK / 09.09D dns-resolver work (2026-11-09 evening)

A fresh agent session should land here after AGENTS.md. Work context:
the 09.09D boot-persistent root unit's **device DNS resolver**
(`re.installer`, dnsmasq over loopback) and the re-arm chain's
intermittent failure states. Read
[findings/09](findings/09-device-dns-resolver.md) +
[findings/10](findings/10-boot-rearm-and-boot-window.md) first — they
carry the full record; this file is the operational brief.

## State correction (added later the same evening — read this first)

While widening the block after the owner reported ads still visible on
re-render, a **sttc-\*** static-art tier was identified (verified live
via dnsmasq `--log-queries`: `sttc-az-recommend-ui` and `sttc-bas`,
CNAME'd to cdn77) and added to `ADSFW_HOSTS`. Package 1.0.5 with the
wider list went on the TV, but its postinst had a **broken
restart-always edit: it killed the running dnsmasq and never
relaunched it** (the start code sat behind an `elif` mark). Net state
at handoff:

- `pidof dnsmasq` = **empty** — the resolver is, or may resolve to,
  down; `resolv.conf` lane state **unknown** (loopback or rewritten by
  the DHCP lease script — read it first).
- The owner reports the TV **still has internet** — do not trust that
  as "DNS works"; it may be a DHCP rewrite or app-side cached lookups.
  Probe with `cat /etc/resolv.conf` + `pidof dnsmasq` before anything.
- The on-TV `dnsblock.conf` (deployed by the 1.0.5 data tree) ALREADY
  carries the sttc hosts — **relaunching dnsmasq is all that's needed**
  to get the widened block live:
  `ssh … 'cd /APPS/.re_sshd && ./dnsmasq --no-daemon --listen-address 127.0.0.1 --port 53 --resolv-file=$D/resolv.conf.orig --conf-file=$D/dnsblock.conf --log-facility…'`
  (mirror the exact flags from the stage in
  `tools/u7q/scripts/make_min_installer.py`), then verify
  `nslookup rsc-ads` and `nslookup sttc-bas` both NXDOMAIN.
- The `tools/u7q/scripts/make_min_installer.py` tree (uncommitted)
  carries the **fixed** 1.0.5: `else`-branch restart semantics (kill
  if-running, then always start), plus the `tr` PATH fix and the sttc
  tier. **The fixed build was never built nor sh -n-verified nor
  deployed** — the next agent rebuilds, verifies `sh -n` on the
  extracted postinst, and reinstalls (one-SSH opkg with
  `LD_LIBRARY_PATH=/usr/local/lib`). That closes the risk that a future
  package upgrade leaves the TV resolver-less again.
- Root SSH answered throughout the evening; assume it stays up but
  re-sweep per the TV facts below.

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

## Earlier evening state (verified up to ~15:35)

- Steady state was good: resolver live (lane W, NXDOMAIN on the
  version-2 ad families), OTA/DoH freeze REJECTs present, adsfw belt
  filling per boot, dropbear up after the mains cycle.
- The re-render capture showed the version-3 `sttc-*` tier still
  serving artwork (top row + tiles) while the version-2 names were
  already NXDOMAIN — that is why the block was widened (see the
  correction above).
- **The ~1-minute boot window** stands: ads render before root-scoped
  stages land (findings/10 has the design options — lane-W-early vs a
  longer verify window).
- `re.installer 1.0.5` (the sttc-widened build with the broken restart
  block) is on-device; the IPK staged at `pub/installer_e.ipk`
  (gitignored) mirrors it and `/APPS/installer_e.ipk` on the TV.
  `version 1.0.4` references elsewhere in these docs predate the
  evening's bump.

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
