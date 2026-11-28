# 08 — Ad removal on VIDAA, standard tier (2026-11-08)

Owner-scoped ad-removal on the boot-persistent-root unit. Deployed as an
`adsfw` stage inside the `re.installer` postinst (the same boot-timed
root context that already applies the OTA freeze), after mapping this
unit's own domain surface — the GBR build ships the **EU variants** of
the reference endpoint families.

## This unit's ad/telemetry host families (verified from `/APPS/domain/domain_list.json`, `ReleaseDate 2026-08-03`)

- **Tier 1 — telemetry/event beacons:** `evt-eu`, `ter-jrnl-eu`,
  `exc-jrnl-eu`, `policy-jrnl-eu`, `dvcstatus-dataretrv`, `file-ul`
- **Tier 2 — ad content + promo rows:** `rsc-ads`, `rsc-mntz`
  (monetization), `recommend-ui-eu`, `home-ui-eu`, `layout-ui-eu`,
  `topic-ui-eu`, `abtest-tv`, `sport-vidaa`
- **Kept allowed** (function-critical or owner-chosen): `ota-tv`,
  `upgrade-plc-tv-eu` (and their shared CDN `131.189.69.51` — frozen
  anyway per the owner's OTA decision), `vidaa-base-auth-eu`,
  `oauth-auth-eu`, `geo-bas-eu`, `bas-eu`, `time-bas-eu`, the voice
  family (`voice-eu`, `vidaa-voice-eu`, `tts-voice-eu`, `google-voice`,
  `amazon-voice`, `partners-voice`, `iot-voice-eu`, `base-ai/-iot`),
  the detail/search/category/member/params UI family, `appstore/odinstore`,
  `web`/`domain`.
- `dohServers: dns.google/dns-query` + `dohDomains: vidaahub.com` — the
  DoH bypass is already dead on this unit: the OTA-freeze firewall blocks
  the `8.8.8.8/8.8.4.4` DNS/DoH lane at boot, so vidaahub lookups fall
  back to the LAN resolver where any resolver-side rules can also apply.

## The adsfw stage (in the `re.installer` postinst, boot-timed)

1. `adsfw.hosts` ships inside the IPK (`./APPS/.re_sshd/adsfw.hosts`,
   14 hosts, redact/comment-annotated) and the postinst moves it into
   `/APPS/.re_sshd/` (the mv list needed its own row — the package-tree
   `SRC → D` move only handled dropbear/key/keys before).
2. Background stage on boot: `sleep 25` (LAN DNS needs ~25–35 s after
   cold boot — the reference record's findings 12), then per host:
   `/usr/local/bin/busybox nslookup <host>` → A records →
   `iptables -I OUTPUT N -d <ip> -j REJECT` (idempotent via `-C`),
   appending `resolved <host> -> <ip>` lines to
   `/APPS/.re_sshd/adsfw.log`. IPv6 answers are skipped
   (`ip6tables` is absent; the family record keeps the kernel-side
   block v4-only).
3. Resolver lesson (logged as a trap): **`cut` is absent from the
   postinst PATH; the busybox wrapper `"$BUSY" cut` is the working
   form** — the first run wrote 14 `command not found` lines and zero
   rules.
4. Measured deployed run (manual drive of the stage during the deploy):
   14 Tier-1/2 hosts resolved; 12 v4 rules inserted (14 − 2 duplicates
   for shared CDN IPs), 15 total OUTPUT REJECTs incl. the 3
   OTA/DoH freeze rules. The boot-persistent cycle re-fires this on
   every cold boot.

## Fallback behavior (what the owner should expect)

Blocking `recommend/home/layout/topic` renders the home's sponsored /
fresh / themed rows empty — the reference's own deployed posture; the
apps row (installed apps), inputs and Settings still resolve (those go
through the local app registry, not the blocked UI endpoints). Ad-tiles
from `rsc-ads` fail silently. The DoH note above means the ads can't
workaround the block via their vendor-supplied DoH path.

Teardown: remove the `adsfw.hosts` mv + stage from the postinst (or
uninstall the package per findings 05) and delete the OUTPUT REJECTs
for the resolved IPs; the IPs are logged per-host in
`/APPS/.re_sshd/adsfw.log`.

## Boot-test note (honest)

The sysrq restart used for the boot-level test left the TV's network
stack down this time: after `echo b > /proc/sysrq-trigger` the box went
dark on all measured ports (`8008/36669/3366` closed). No boot-side
adsfw+root evidence could be gathered from the network lane; the
previous sysrq boot (finding 06) DID re-arm — this run's crash dark
state is consistent with an emergency-restart leaving the wireless
stack un-initialized; **a mains cycle by the owner is the recovery
path** (the persistence stack is intact on disk: `services/re_sshd`,
pristine serviceList backup, installer IPK, packaged adsfw hosts).

## Boot-native run (verified, owner mains cycle 2026-11-08)

After the power cycle: `uptime 43.94 s`, root session restored (`Uid 0`, `CapEff 000001ffffffffff`), dropbear pid **2485** (fresh), adsfw.log carries the boot-native resolve run (111 lines across deployed history), and the kernel plane measured **15 OUTPUT REJECTs** (3 freeze + 12 ad v4 rules) within the first minute of boot.

The ad-removal state is now boot-native, no-manual-work: every cold boot re-fires resolve + block, so no LAN machine ever has to fight the per-IP movement explicitly.

> **2026-11-09 update:** the blocking moved to a domain-level device
> resolver (static dnsmasq over loopback, lane W) — see
> [09](09-device-dns-resolver.md); the per-IP stage above is retained as
> the hardcoded-IP backstop. The same-day caveat sits there too: the
> every-boot re-arm lanes stopped firing after the forced-reboot test,
> so the resolver + this stage currently need a manual `opkg` re-arm
> until the service/hook contexts are patched (recovery playbook in 09).

## 19-day drift annex (2026-11-28, uptime 18.9 days)

Root **persisted and stayed live** the whole time (dropbear running since
the 2026-11-09 boot; `re_sshd` serviceList entry, service dir, installer
IPK all intact). What drifted over the long uptime:

- **The ad rules churned down** from the boot-time 17 to 5 OUTPUT
  REJECTs (the 3 freeze rules + 2 ad IPs the last small resolve loop
  re-added). The vendor's firewall maintenance is the suspect for the
  ad-half loss over multi-week uptimes; the freeze half survives because
  the postinst re-applies it on every install event. Fix applied
  2026-11-28: the resolve+insert loop re-run as root over the full
  14-host list — OUTPUT REJECTs back to **20** (3 freeze + 17 ad v4
  rules; the extra 3 vs the original 15 are new CDN A-records the hosts
  picked up since 11-09: `20.170.91.169` for the UI family and
  additional `216.137.44.x` sport edges).
- **The launcher lane died with the Mac, not the TV**: the server was
  down (20 days of Mac sleep) and the Mac's DHCP address moved
  `.195 → .167` — the Home tile pointed at the dead address. Fixed per
  the DEPLOY.md host-move rule: server restarted (tokens auto-refreshed
  after the 2-day access window; refresh-token path worked), then
  `selfinstall.html` loaded from the new origin — the registry now reads
  `http://192.168.0.167:8770/`.

**Wiring regression found and fixed 2026-11-28 (the real 19-day drift).**
The deeper layer: since the fork's later records moved the block to the
on-device resolver (dnsmasq, [09](09-device-dns-resolver.md), tiers
through [11](11-the-tier-ladder.md)), the ad kill lives at
`nameserver 127.0.0.1`; the kernel REJECTs are the belt. Root and the
resolver never died — what churned was **lane W**: DHCP rewrote
`/var/local/etc/resolv.conf` (the `/etc` symlink target) back to the
router mid-uptime, so the vendor's apps bypassed the resolver and the
ads returned while everything else stayed up. Re-applied lane W by hand
(verified: tier names NXDOMAIN on the default path, benign auth host
resolves). The durable fix shipped the same hour: a **wiring self-heal
watch loop** added to the `re_sshd` service (`source/re_sshd/index.js`
in this guide carries the deployed copy) — every 30 min it reads the
wiring file (world-readable) and, if `127.0.0.1` is gone or dropbear's
8008 LISTEN disappeared, fires one re-arm (`54`+`53` through the
superwatch socket), which re-runs the root postinst: lane W re-wired,
freeze + adsfw re-applied, dropbear/dnsmasq restarted. uid 314 cannot
write the root-owned wiring file (other=r--), so the re-arm path — not
a direct rewrite — is the correct mechanism. Live at next boot; the
iptables belt restore from earlier today (20 REJECTs) stays as
backstop.
