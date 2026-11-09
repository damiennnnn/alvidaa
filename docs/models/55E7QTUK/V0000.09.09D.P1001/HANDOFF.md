# Handoff — 55E7QTUK / 09.09D dns-resolver work (2026-11-09 evening)

A fresh agent session should land here after AGENTS.md. Work context:
the 09.09D boot-persistent root unit's **device DNS resolver**
(`re.installer`, dnsmasq over loopback) and the re-arm chain's
intermittent failure states. Read
[findings/09](findings/09-device-dns-resolver.md) +
[findings/10](findings/10-boot-rearm-and-boot-window.md) first — they
carry the full record; this file is the operational brief.

## State — CLOSED OUT (updated late evening 2026-11-09; read this first)

The broken-1.0.5 outage below is **resolved and regression-proofed**;
the wider sttc block plus the fixed restart semantics are live.

- **The outage's shape** (for the record): 1.0.5 (sttc-widened) had a
  broken restart-always edit — postinst killed the running dnsmasq and
  never relaunched it. At rescue time lane W had **held**
  (`resolv.conf` = `nameserver 127.0.0.1`; the DHCP lease script never
  rewrote it) while dnsmasq was dead (no pid, nothing on :53) — the
  system resolver pointed at a dead listener.
- **Rescue** was a plain relaunch with the stage's exact flags from
  `/APPS/.re_sshd`, then verified: benign resolve through upstream
  (`vidaa-base-auth-eu` → 131.189.128.123) and **`rsc-ads`,
  `sttc-bas`, `sttc-az-recommend-ui` all NXDOMAIN** — the widened
  block live.
- **Fixed 1.0.5 deployed**: rebuilt from the builder, packaged
  postinst `sh -n`-clean (on the **real file** — see the trap below),
  md5-matched transfer
  (`0ecd1954c990ecef3144f737491a4cbc`), then
  `opkg install --force-reinstall` ("Reinstalling… Configuring… opkg
  install succcess"). Packaging traps: the postinst is a file at the
  IPK's **control root** (`ar x <ipk>` → `./postinst`), and `sh -n`
  with an empty path silently parses stdin and "passes"; and
  **same-version reinstall needs `--force-reinstall`** (plain install
  no-ops on an equal version).
- **Restart-always proven live: dnsmasq pid 8134 → 8774.** The
  postinst killed the rescue instance and relaunched fresh — the
  kill-without-relaunch shape that stranded the resolver cannot recur
  from this tree.
- **`tr` correction**: the old "tr PATH fix" plan was a misdiagnosis —
  the vendor busybox has **no `tr` applet at all** (rc=127 "applet not
  found"). The builder now drops the pipe entirely (inert until the
  next build; dnsfw's "block reply:" stays cosmetically empty until
  then). See findings/10's corrected PATH-traps list + evening update.
- **The adsfw belt at 5 rules is the revised steady state, not a
  failure**: 3 freeze REJECTs (8.8.8.8, 8.8.4.4, 131.189.69.51 OTA) +
  `evt` + `ter-jrnl` only. The blocked ad families never resolve, so
  they never enter the belt; the earlier "3 freeze + 12 adsfw = 15"
  numbers predate the DNS-block tier (details in findings/10's evening
  update).

Flat state for the record: **`re.installer 1.0.6`** installed
(differential vs the fixed 1.0.5: a fourth blocking tier
`crtv-mntz.vidaahub.com` — the third-generation static-art family,
found serving live via the logged resolver minutes after tiers 1–3
verified NXDOMAIN; hunt method + evidence in
[findings/11](findings/11-the-tier-ladder.md) — plus `--log-queries`
now staged in the resolver launch, so query/reply traffic lands in
`$D/dnsmasq.log` continuously and the next tier huntable without an
instrumented relaunch; md5 `c92ba5bad8997bbb2e23f7eedbe605e6`,
`pub/installer_e.ipk` = `/APPS/installer_e.ipk`). Resolver live on
lane W (pid 13938 after the postinst re-run), all four tiers NXDOMAIN,
freeze + belt present, dropbear up. Root SSH answered throughout;
still never remote-reboot this unit.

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

## Earlier evening state (verified up to ~15:35 — historical, see the state section)

- Steady state was good: resolver live (lane W, NXDOMAIN on the
  version-2 ad families), OTA/DoH freeze REJECTs present, adsfw belt
  filling per boot, dropbear up after the mains cycle.
- The re-render capture showed the version-3 `sttc-*` tier still
  serving artwork (top row + tiles) while the version-2 names were
  already NXDOMAIN — that is why the block was widened.
- The one-page bump to the broken 1.0.5 and its rescue/close-out are
  recorded in the state section above; `version 1.0.4` references in
  these docs predate the evening's bump.

## Open threads (next session, ordered)

1. **Boot-window design decision** — findings 10 "Design options"
   section (owner decides: lane-W-early vs a longer verify window vs
   document-and-live). The 1.0.5 restart-always semantics are already
   deployed and proven, so a design change would be a **1.0.7 bump**
   (1.0.6 was paid for by the tier-4 widen — findings/11); keep all
   the stage-order rules (mv before gates,
   `--no-daemon`, `--arch mtk9603`, safe-degrade restore) and drop the
   `tr` pipe while in there (the builder already does).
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

- Re-arm over SSH (include `--force-reinstall` when the staged IPK's
  version equals the installed one — plain install no-ops):
  `ssh -p 8008 … root@<ip> 'export LD_LIBRARY_PATH=/usr/local/lib:$PATH; opkg install --force-reinstall /APPS/installer_e.ipk'`
- Page re-arm (no SSH): repo root → `python3 tools/probe-serve.py 8790`;
  then via the Pi server's `/api/open?url=<my-host>:8790/launcher/phase3-arm14.html?v=<fresh>`.
- Teardown resolver: `/APPS/.re_sshd/dnsmasq-stop.sh` (over SSH).
- Rebuild the IPK: `python3 tools/u7q/scripts/make_min_installer.py --arch mtk9603 "$(cat server/keys/e7qtv-root.pub)" /tmp/out.ipk`
  (needs `tools/u7q/bin/dnsmasq` — `tools/u7q/scripts/build_dnsmasq.sh`).
- Verify a rebuilt IPK's postinst: `ar x <ipk>`, then
  `sh -n ./postinst` **with a path** — the postinst sits at the
  control root, and a bare `sh -n` parses stdin and always "passes".
- Lookups/log checks on the TV (dropbear PATH has no `tail`; and the
  vendor busybox has no `tr` applet at all): use
  `B=/usr/local/bin/busybox; $B nslookup <host> 127.0.0.1`,
  `$B tail -$n file`, `$B grep`, `$B md5sum file`.
- Diagnostics from a browser page: `launcher/phase3-diag-e7q.html`
  (edit its read list per question), results append to
  `probe-report.json` in the serve cwd. The single-read page pattern is
  the reliable one on this webview (findings 03 runner trap).
