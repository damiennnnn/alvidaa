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
  `tr`, which is not on the postinst PATH — the dnsfw "block reply:" is
  empty always. Use `"$BUSY" tr '\n' ' '`.
- `dnsmasq --pid-file=$D/dnsmasq.pid`: with `--no-daemon` the pid file
  was absent this boot (pid came from `pidof`). Harmless — the stop
  script and degrade path fall back to `pidof` — but the stage's
  "already answering (pid …)" line reads blank. Prefer `pidof` in the
  message.
- Remote tooling notes: `ls --time-style=` is not supported by the
  vendor busybox `ls` applet (use plain `ls -l`); `head -6 file | next`
  chains break when `head` is the last pipe element as root (Broken
  pipe noise).

## Current steady state (for the record)

`re.installer 1.0.4` installed (`Architecture: mtk9603`); installer
1.0.4 IPK staged at `pub/installer_e.ipk` (local, gitignored `pub/`);
`/APPS/installer_e.ipk` mirrors it on the TV for the SSH re-arm lane
(`LD_LIBRARY_PATH=/usr/local/lib` + `opkg install`); the v2 thin hook
(`/var/local/otaTest.sh`, v1 archived in `otaTest.v1.bak`,
`hook.off` kill-switch) remains armed; the arm/diag pages live in
`launcher/` and need `tools/probe-serve.py` (committed) as their origin
serving the repo root on any LAN port.
