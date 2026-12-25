```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0008                           cn-campus-net-rfc
Category: Best Current Practice                          December 2026
Status: ACTIVE
```

# RFC 0008: 防断联远程切换与超时自动回滚定时器规范

## Abstract

当运维人员的 SSH 会话经由正在重建的代理容器转发时，在 SSH 前台执行 `docker compose up -d --force-recreate` 会断开会话并中断容器启动。本文给出基于 `systemd-run` 脱离会话切换与超时自动回滚定时器的操作步骤，并记录 2026-12-25 的一次实际回滚事件及并发加固要求。

## 1. 症状、根因与直接命令

- **症状**：执行容器重建命令后 SSH 立刻断开，代理端口无法连通，新容器未完成启动。
- **根因**：SSH 流量经过被重建的代理容器；旧容器停止时隧道中断，前台重建进程收到 `SIGHUP` 而中止。

使用以下四步完成无断联切换（高丢包链路建议将 `180` 放宽至 `360–600` 秒）：

```bash
# 1. 在一次性临时容器中校验新配置，不改动在线容器
docker run --rm --user 10001:10001 -v "$NEW_REL/runtime:/config:ro" -v "$CERTS:/certs:ro" \
  "$IMAGE" -t -d /tmp/mihomo -f /config/server.yaml

# 2. 布防独立于 SSH 的超时自动回滚定时器（先清除旧失败态）
systemctl reset-failed proxy-deadman.timer proxy-deadman.service 2>/dev/null || true
systemd-run --collect --unit=proxy-deadman --on-active=180 /bin/bash "$MAINT/rollback.sh"
systemctl is-active proxy-deadman.timer

# 3. 切换操作通过 systemd-run 脱离 SSH 会话执行，避免中途收到 SIGHUP
systemd-run --collect --unit=proxy-swap --on-active=2 /bin/bash "$MAINT/swap.sh"

# 4. 外部客户端完成探活且 SSH 验证 HEALTH=healthy 后撤防，并确认对应 service 未运行
systemctl stop proxy-deadman.timer
systemctl is-active proxy-deadman.service || true
```

## 2. 事故记录（2026-12-25 `09:43Z–09:47Z`）

1. `09:43:56Z`：新 release 目录完成构建，临时容器 `mihomo -t` 校验通过，布防 `systemd-run --unit=jp-v5-deadman --on-active=180 rollback.sh`。
2. `09:44Z`：在 SSH 前台执行 `docker compose up -d --force-recreate mihomo`。旧容器停止时宿主机 Clash Verge 隧道断开，SSH 会话被远端关闭，前台命令收到 `SIGHUP` 未完成启动。
3. `09:47:01Z`（第 `180` 秒）：运行于 VPS `systemd` 的 `jp-v5-deadman.timer` 自动触发 `rollback.sh`，在无人工介入与无外部连接的情况下恢复旧 release `20261031T095525Z-3e6001ab`，端口 `443`/`8443`/`12443` 恢复 `OPEN`，`HEALTH=healthy`。

## 3. 订阅文件原子发布与管理通道冗余

- **原子发布**：公开订阅文件采用同目录临时文件写入、`chown 10001:10001`、`chmod 400`、`mv -f` 原子替换；Caddy `file_server` 无需重启，旧文件备份至 `backup/*.orig`。
- **管理通道冗余**：除常规 SSH（`ED25519`、`StrictHostKeyChecking=yes`）外，保留云厂商带外控制台（如 Linode Weblish/LISH），用于在代理、Docker 与 SSH 同时中断时接管系统。

## 4. 勘误与安全加固要求（2026-12-25 复核，#178–#186）

1. **互斥与边界竞态**（#178, #179）：`swap.sh` 与 `rollback.sh` 须共用全局排他 `flock` 锁；`rollback.sh` 首步须清理未结束的切换进程树。撤防时除执行 `systemctl stop proxy-deadman.timer` 外，还须校验 `proxy-deadman.service` 未处于激活或运行态。
2. **高丢包窗口与幂等清理**（#180, #183, #184）：`systemd-run` 应附带 `--collect` 并在布防前执行 `reset-failed`，布防后断言定时器处于 `active` 态。在 `254 ms / 25%` 丢包环境下串行探测 17 个节点容易超过 `180 s`，超时窗口应放宽至 `360–600 s` 并改用有界并发探活。回滚脚本须幂等清理半创建的残留容器并配置重试。
3. **预检、原子发布与管理面解耦**（#181, #182, #185, #186）：临时容器 `-t` 校验不检查宿主机端口冲突，上线前须比对宿主机监听表。临时订阅文件应在 `umask 077` 下写入非公开暂存目录，再按 Caddy 运行进程身份设置 `0440` 与属主并立即做本地 `HTTP 200` 自检；备份应保留至少 5 个带时间戳与摘要的不可变版本槽，而非单一 `*.orig` 文件。运维端应将服务器 SSH 管理端口与地址置顶设为物理接口 `DIRECT,no-resolve`，使 SSH 脱离代理容器自举。

## 相关论文与标准

- [1] Hayashibara N., Défago X., Yared R., Katayama T.（JAIST）. *The φ Accrual Failure Detector*. IEEE SRDS, 2004. [DOI](https://doi.org/10.1109/RELDIS.2004.1353004)（管理通道探测与超时阈值设计背景。）
- [2] Harsh V., Meng T., Godfrey P. B., Agrawal K.（UIUC / LBNL）. *Flock: Accurate Network Fault Localization at Scale*. ACM CoNEXT, 2023. [DOI](https://doi.org/10.1145/3595289)（被动遥测与主动探测融合定位故障。）
- [3] Molero E. C., Vanbever L., Vissicchio S.（ETH Zürich / UCL）. *FAst in-network GraY failure detection for ISPs (FANcY)*. ACM SIGCOMM, 2022. [PDF](https://edgarcosta.ch/docs/sigcomm22_fancy_paper.pdf)（说明为何仅靠 ICMP/单次探活会漏掉局部灰故障。）
