# 10 — The boot re-arm fires again; the resolver's ~1-minute boot window (2026-11-09)

Afternoon addendum to [09](09-device-dns-resolver.md) after the owner's
latest mains cycle. Every claim below is from a root read on the booted
unit (`ssh -p 8008 root@192.168.0.246`, `server/keys/e7qtv-root`).

## The re-arm lane fires per-boot again

Boot of ~15:20 (uptime read 145 s): dropbear pid 2496 up, **dnsmasq 2816
running**, `/etc/resolv.conf` = `nameserver 127.0.0.1` (lane W held),
`dnsfw.log` ends `dns verified via 127.0.0.1 (lane W)`, 3 OTA/DoH freeze
REJECTs + the adsfw belt filling (`adsfw.log`: rules=1 → 2, loop
resolving through the system resolver). A blocked-family lookup
(`nslookup rsc-ads.vidaahub.com`) returns **NXDOMAIN through the
resolver the system actually uses** — domain-level filtering is live on
this boot with zero manual steps.

The silent-ness of the previous two boots (findings 09, serviceList
`start()` never ran, `boot_marker` ENOENT) **did not recur here** — the
service lane fired, or a different consumer of the same lanes ran — so
the re-arm states in 09 are intermittent-context, not permanent. The
`boot_marker.txt` file remains ENOENT (the diag read plan should
re-check it on future boots and the PHOENIX_LIB question stays open).

## The boot window (the "ads after a mains cycle" symptom)

Root-scoped state arrives ~40–90 s into a cold boot: the postinst
re-runs from the re-arm lane, both background stages `sleep 25`, the
adsfw resolve loop paces its hosts over ~1.3 s each, and lane W rewrites
the resolver only when the stage reaches it. In that window the
UI renders home rows against the vendor DNS — ads visibly present —
and it reads as "filtering broke" if you look immediately. On this
boot, waiting one minute is all the fix there is.

**Design options for the next iteration** (the owner decides):

1. Run lane W **first** in the postinst (before the OTA freeze), with a
   fallback to the later stage if the upstream capture is empty at
   pre-DHCP time — the rewrite itself needs no working DNS; only the
   verify does. Keep the verify loop where it is.
2. Extend the verify window (4 × 6 s → 10 × 15 s) so a slow association
   (findings-12 note: Wi-Fi/DHCP 25–35 s) can't trip `DNS DEGRADE` on a
   cold boot.
3. Keep as-is and document that the first minute of a cold boot shows
   ads (fastboot compromise; the owner already lives with ad-less
   steady state).

## Cosmetic PATH traps the stage introduced (fix at the next postinst bump)

- postinst line ~138: the "block reply:" capture pipes through bare
  `tr` (empty in dnsfw). ~~Use `"$BUSY" tr '\n' ' '`.~~ **Corrected the
  same evening: `$BUSY` is not the issue — the vendor busybox has no
  `tr` applet at all** (`rc=127 "applet not found"`, `--list` confirms).
  The builder now drops the pipe entirely (the `head -2` capture can
  log multiline); deploy with the next bump, "block reply:" stays
  cosmetically empty until then (see the evening update below).
- `dnsmasq --pid-file=$D/dnsmasq.pid`: with `--no-daemon` the pid file
  was absent this boot (pid came from `pidof`). Harmless — the stop
  script and degrade path fall back to `pidof` — but the stage's
  "already answering (pid …)" line reads blank. Prefer `pidof` in the
  message.
- Remote tooling notes: `ls --time-style=` is not supported by the
  vendor busybox `ls` applet (use plain `ls -l`); `head -6 file | next`
  chains break when `head` is the last pipe element as root (Broken
  pipe noise).

**Current steady state (for the record — superseded by the evening
update below):** `re.installer 1.0.4` installed (`Architecture:
mtk9603`); IPK staged at `pub/installer_e.ipk` (local, gitignored
`pub/`); `/APPS/installer_e.ipk` mirrors it on the TV for the SSH
re-arm lane (`LD_LIBRARY_PATH=/usr/local/lib` + `opkg install`); the
v2 thin hook (`/var/local/otaTest.sh`, v1 archived in `otaTest.v1.bak`,
`hook.off` kill-switch) remains armed; the arm/diag pages live in
`launcher/` and need `tools/probe-serve.py` (committed) as their origin
serving the repo root on any LAN port.

## Evening update — sttc widening, the resolver outage, and the fixed 1.0.5 in place (2026-11-09 15:2x–16:0x)

Every claim root-read live on the unit while it happened.

- **The sttc widening + the outage it caused.** The re-render capture
  still showed top-row/tile artwork under version-2 NXDOMAINs;
  `--log-queries` named the version-3 tier: `sttc-az-recommend-ui` and
  `sttc-bas` (static art, CNAME to cdn77). `ADSFW_HOSTS` was widened,
  the on-device `dnsblock.conf` carries 16 families including both
  sttc names, and the widened build went out as 1.0.5 — but that
  build's postinst had a **broken restart-always edit: it killed the
  running dnsmasq and never relaunched it** (the start code was parked
  behind an `elif` mark). Net state at rescue time: no dnsmasq pid,
  nothing on :53, **while lane W held** (`resolv.conf` =
  `nameserver 127.0.0.1`, DHCP never rewrote it) — i.e. the system
  resolver pointed at a dead listener. That is the failure shape the
  restart-always semantics are meant to exclude.
- **The rescue was a plain relaunch** with the stage's exact flags
  from `/APPS/.re_sshd` (`--no-daemon --pid-file=… --listen-address
  127.0.0.1 --port 53 --resolv-file=$D/resolv.conf.orig
  --conf-file=$D/dnsblock.conf --log-facility=… --local-service
  --cache-size=150`, stdio redirected, backgrounded) — verified by a
  benign resolve through upstream (`vidaa-base-auth-eu` →
  131.189.128.123) and **NXDOMAIN on `rsc-ads`, `sttc-bas`,
  `sttc-az-recommend-ui`** through 127.0.0.1.
- **Fixed 1.0.5 built, verified, reinstalled.** Rebuild
  (`make_min_installer.py --arch mtk9603`), md5-matched transfer, and
  `opkg install --force-reinstall /APPS/installer_e.ipk` →
  "Reinstalling… Configuring… opkg install succcess". Two traps worth
  keeping:
  - **`sh -n` must hit the real file.** The IPK's postinst is a file
    at the **control root** (`ar x <ipk>` → `./postinst`), not in
    data.tar.gz; `sh -n $(find … | head -1)` with an empty expansion
    parses **stdin** and "passes" without checking anything — the
    first verify this evening did exactly that.
  - **Same-version reinstall needs `--force-reinstall`** — the
    recovery playbook's plain `opkg install` quietly no-ops ("already
    installed") when the staged IPK's version equals the installed
    one; only `--force-reinstall` re-runs the postinst.
- **Restart-always semantics proven live.** The postinst killed the
  rescue instance and relaunched a fresh dnsmasq: **pid 8134 → 8774**.
  The broken 1.0.5 would have left no second pid — that pid change is
  the regression test for any future postinst restart edit.
- **The adsfw belt at 5 rules is the revised steady state, not a
  failure.** This boot's belt: 3 freeze REJECTs (8.8.8.8, 8.8.4.4,
  131.189.69.51 OTA) + `evt-eu` (4.182.131.30) + `ter-jrnl-eu`
  (20.170.76.123) only. The blocked ad families **never enter the
  belt**: the resolver NXDOMAINs them at the domain level, so the
  belt's own resolve loop cannot turn them into IPs. The "12
  adsfw rules of 15 total" numbers predate the DNS-block tier on this
  unit; on a DNS-blocked boot expect 3 freeze + the resolvable
  telemetry endpoints, and `adsfw applied: rules=0` on belt re-runs
  is the idempotent (already-present) count, not emptiness.
- **The `tr` "PATH fix" diagnosis was wrong** (see the corrected
  bullet in the PATH-trap list above): no `tr` applet exists in the
  vendor busybox. Builder edited to drop the pipe — inert until the
  next build.
- Staged artifacts for the record: `pub/installer_e.ipk` =
  `/APPS/installer_e.ipk`, md5
  `0ecd1954c990ecef3144f737491a4cbc` (fixed 1.0.5, 870192 bytes).
  *(Superseded the same evening by 1.0.6 — tier 4 (`crtv-mntz`) + the
  `--log-queries` staging — see [11-the-tier-ladder.md](11-the-tier-ladder.md).)*
