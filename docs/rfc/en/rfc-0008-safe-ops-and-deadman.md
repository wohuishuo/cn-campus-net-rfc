```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0008                           cn-campus-net-rfc
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0008: Disconnect-Safe Remote Cutover and Deadman Auto-Rollback Timers

## Abstract

When an operator's SSH session traverses the proxy container being recreated, running `docker compose up -d --force-recreate` in the SSH foreground drops the session and aborts container startup. This document specifies a detached cutover procedure using `systemd-run` alongside an automatic deadman rollback timer, records an actual rollback incident from 2026-12-25, and lists concurrency hardening requirements.

## 1. Symptoms, Root Causes, and Direct Commands

- **Symptom**: Running a container recreate command immediately disconnects SSH, proxy ports become unreachable, and the new container fails to finish starting.
- **Root Cause**: SSH traffic traverses the proxy container being replaced; stopping the old container severs the tunnel, sending `SIGHUP` to the foreground recreate process and aborting it.

Use the four steps below for a disconnect-safe cutover (on high-loss links, extend `180` to `360–600` seconds):

```bash
# 1. Validate the new config in a disposable container without touching the live service
docker run --rm --user 10001:10001 -v "$NEW_REL/runtime:/config:ro" -v "$CERTS:/certs:ro" \
  "$IMAGE" -t -d /tmp/mihomo -f /config/server.yaml

# 2. Arm a deadman rollback timer independent of SSH (clear any prior failed state first)
systemctl reset-failed proxy-deadman.timer proxy-deadman.service 2>/dev/null || true
systemd-run --collect --unit=proxy-deadman --on-active=180 /bin/bash "$MAINT/rollback.sh"
systemctl is-active proxy-deadman.timer

# 3. Run the cutover detached from the SSH session via systemd-run to avoid SIGHUP
systemd-run --collect --unit=proxy-swap --on-active=2 /bin/bash "$MAINT/swap.sh"

# 4. Disarm only after external client probing succeeds and SSH confirms HEALTH=healthy;
#    verify the associated service is not running
systemctl stop proxy-deadman.timer
systemctl is-active proxy-deadman.service || true
```

## 2. Incident Log (`2026-12-25 09:43Z–09:47Z`)

1. `09:43:56Z`: The new release directory was built, disposable-container `mihomo -t` validation passed, and `systemd-run --unit=jp-v5-deadman --on-active=180 rollback.sh` was armed.
2. `09:44Z`: `docker compose up -d --force-recreate mihomo` was executed in the SSH foreground. Stopping the old container dropped the host's Clash Verge tunnel, closing the SSH session remotely and aborting the foreground command via `SIGHUP` before startup completed.
3. `09:47:01Z` (at `180` seconds): `jp-v5-deadman.timer` running under VPS `systemd` triggered `rollback.sh` automatically with no operator intervention or external connectivity, restoring release `20261031T095525Z-3e6001ab`. Ports `443`/`8443`/`12443` returned to `OPEN` and `HEALTH=healthy`.

## 3. Atomic Subscription Publishing and Management-Channel Redundancy

- **Atomic publishing**: Write public subscription files to a temporary file in the same directory, run `chown 10001:10001` and `chmod 400`, then replace atomically via `mv -f`. Caddy `file_server` requires no restart; previous files are backed up to `backup/*.orig`.
- **Management-channel redundancy**: Alongside regular SSH (`ED25519`, `StrictHostKeyChecking=yes`), retain the cloud provider's out-of-band console (e.g., Linode Weblish/LISH) to recover when the proxy, Docker, and SSH fail simultaneously.

## 4. Errata and Security Hardening Requirements (2026-12-25 Review, #178–#186)

1. **Mutual exclusion and boundary races** (#178, #179): `swap.sh` and `rollback.sh` must share a global exclusive `flock` lock; the first step of `rollback.sh` must terminate any unfinished cutover process tree. When disarming, in addition to `systemctl stop proxy-deadman.timer`, verify that `proxy-deadman.service` is neither active nor running.
2. **High-loss window and idempotent cleanup** (#180, #183, #184): Invoke `systemd-run` with `--collect`, run `reset-failed` beforehand, and assert that the timer reaches `active` state. At `254 ms / 25%` packet loss, serially probing 17 nodes readily exceeds `180 s`; extend the timeout window to `360–600 s` and switch to bounded concurrent probes. Rollback scripts must idempotently clean up half-created leftover containers with retries.
3. **Pre-flight checks, atomic publishing, and control-plane decoupling** (#181, #182, #185, #186): Disposable `-t` validation does not check host port conflicts; diff against the host listening socket table before cutover. Write temporary subscription files under `umask 077` in a non-public staging directory, apply ownership and `0440` permissions matching the Caddy runtime identity, and perform an immediate local `HTTP 200` self-check; retain at least 5 timestamped, digest-tagged immutable backup slots rather than a single `*.orig` file. On the operator workstation, pin the VPS SSH address and management port to the physical interface with `DIRECT,no-resolve` so SSH bootstraps independently of the proxy container.

## References & Standards

- [1] Hayashibara N., Défago X., Yared R., Katayama T. (JAIST). *The φ Accrual Failure Detector*. IEEE SRDS, 2004. [DOI](https://doi.org/10.1109/RELDIS.2004.1353004) (Background on management-channel probing and timeout thresholds.)
- [2] Harsh V., Meng T., Godfrey P. B., Agrawal K. (UIUC / LBNL). *Flock: Accurate Network Fault Localization at Scale*. ACM CoNEXT, 2023. [DOI](https://doi.org/10.1145/3595289) (Combining passive telemetry with active probes for fault localization.)
- [3] Molero E. C., Vanbever L., Vissicchio S. (ETH Zürich / UCL). *FAst in-network GraY failure detection for ISPs (FANcY)*. ACM SIGCOMM, 2022. [PDF](https://edgarcosta.ch/docs/sigcomm22_fancy_paper.pdf) (Explains why ICMP or single-shot health probes miss localized gray failures.)
