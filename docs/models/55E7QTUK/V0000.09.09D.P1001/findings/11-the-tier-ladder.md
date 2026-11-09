# 11 — The tier ladder: resolver vs the vidaahub static-art families (2026-11-09 late evening)

The owner-scoped block runs as a domain-level resolver
([09](09-device-dns-resolver.md)); its host list grew 16 → 17 in one
evening, in four reproducible steps. This is the record of that ladder
**and the hunt method** — the next tier will look exactly like these.

## The pattern: every tier is a vidaahub name CNAME'd onto a CDN

- **TIER 1** (stage baseline) — telemetry/journal beacons:
  `evt`, `ter-jrnl`, `exc-jrnl`, `policy-jrnl`, `dvcstatus-dataretrv`,
  `file-ul`.
- **TIER 2** — ad content + promo rows: `rsc-ads`, `rsc-mntz` (from
  the vendor domain list).
- **TIER 3** — static art: `sttc-<service>.vidaahub.com` → cdn77
  (found ~15:35 via `dnsmasq --log-queries`: art kept rendering while
  the tier-2 names were NXDOMAIN).
- **TIER 4** — `crtv-mntz.vidaahub.com` → `1848524521.rsc.cdn77.org`
  A + AAAA (found 16:10, same method, right after tiers 1–3 verified
  NXDOMAIN from the widened 1.0.5 deploy).

The rsc/mntz sttc/crtv naming shape repeats; the CDN side is one
shared cdn77 strip (bucket ids rotate — the sttc bucket differs from
the crtv one). Blocking the vidaahub name kills the alias chain at the
first hop, so bucket numbers need not be listed.

## The hunt method (checklist for the next tier)

1. **Suspect a tier first.** Symptom: tiles/top-row artwork renders
   while `ADSFW_HOSTS` verify NXDOMAIN and the resolver is alive.
2. **If `--log-queries` is not staged yet** (1.0.6+), instrument live:
   kill-if-running, relaunch with the **stage's flags + `--log-queries`**
   (stdio redirected, backgrounded — see the rescue recipe in the
   HANDOFF; lane W untouched).
3. **Wait 60–90 s** for the TV's periodic refresh, then
   `tail $D/dnsmasq.log`. Hunting: `query[A] <name> from 127.0.0.1`
   answered **`forwarded … to 194.168.x.x`** + `reply <name> is
   <CNAME>` + `reply <cdn> is <ip>` instead of the blocking `config …
   is NXDOMAIN` / cached lines.
4. **Classify by shape**: ad/creative families land on the cdn77 strip
   or carry the rsc/mntz/sttc/crtv markers; telemetry journals are
   already blocked; real content resolves on the `prod-eu-c.az.…`
   hosts (e.g. `account.prod-eu-c.az.vidaahub.com` = benign).
5. **Lookup pass-signal**: busybox `nslookup` prints the status **once
   per address family** — expect **2** NXDOMAIN lines (A + AAAA), not
   1. A benign host reports likewise as ~2 `Address` lines.
6. **Widen in two places, this order.** (a) *On-device immediate*:
   `cp dnsblock.conf dnsblock.conf.bak-<date>-v<N>` (reversibility),
   append `address=<host>/`, kill + relaunch dnsmasq with the stage's
   flags, verify. (b) *Persistent*: builder `ADSFW_HOSTS` + version
   bump + rebuild + `sh -n` the real postinst (it sits at the IPK's
   **control root** after `ar x`; an empty-path `sh -n` parses stdin
   and vacuously "passes" — [10](10-boot-rearm-and-boot-window.md))
   + md5-matched transfer + `opkg install --force-reinstall`.
7. **Same-version reinstall nuance**: a version bump makes plain
   `opkg install` do the right thing; `--force-reinstall` is still the
   safe universal form.

## 1.0.6 shipped (late evening, the record bits)

- md5 `c92ba5bad8997bbb2e23f7eedbe605e6` (870352 bytes);
  `pub/installer_e.ipk` mirrored to `/APPS/installer_e.ipk`.
- "Upgrading re.installer from 1.0.5 to 1.0.6 … Configuring … opkg
  install succcess"; stage relaunched the resolver at pid 13938 —
  restart-always semantics holding through a second upgrade.
- Differential vs 1.0.5: TIER 4 added (17 families), and
  `--log-queries` now **staged in the launch line** — the resolver
  writes query/reply traffic to `$D/dnsmasq.log` continuously
  (~15 KB/quarter-hour measured), so the next tier can be hunted from
  the running resolver with no relaunch at all.
- The mid-hunt on-device edit left
  `/APPS/.re_sshd/dnsblock.conf.bak-1109-v3` = the 16-family
  pre-widen file (reversibility).
- Post-deploy verify: NXDOMAIN on `crtv-mntz`, `rsc-ads`, `sttc-bas`,
  `sttc-az`; benign resolve through upstream; belt unchanged (5
  rules); lane W held; dropbear up.
