```text
Campus Network Working Group                                 wohuishuo
Request for Comments: 0008                                    RelayLab
Category: Best Current Practice                          December 2026
Status: ACTIVE (Battle-Tested in Real Outage Recovery)
```

# RFC 0008: 防断联运维切换协议与 `systemd-run` 死人开关实战复盘

## Abstract

当运维人员的 SSH 会话本身经由正在被修改的 VPN 容器转发时，一次普通的前台 `docker compose up -d --force-recreate` 即可导致自我断联并中断重建。本文记录 2026-12-25 真实发生的一次断联与自动回滚复盘，并给出可复用的零失联切换规范。

## 1. 事故复盘（2026-12-25 `09:43Z–09:47Z`）

1. `09:43:56Z`：阶段化构建新 release 目录，通过一次性临时容器 `mihomo -t` 校验成功，并布防 `systemd-run --unit=jp-v5-deadman --on-active=180 rollback.sh`。
2. `09:44Z`：在 SSH **前台**执行 `docker compose up -d --force-recreate mihomo`。容器进入 `Recreate` 并停止旧容器的瞬间，宿主机 Clash Verge 隧道断开，SSH 连接被远端关闭，前台 `docker compose` 收到 SIGHUP 未完成启动。
3. **`09:47:01Z`（第 180 秒整）**：独立运行于 VPS `systemd` 之上的 `jp-v5-deadman.timer` 自动触发 `rollback.sh`，**零人工、零模型在线依赖**地完整恢复旧 release `20261031T095525Z-3e6001ab`，443/8443/12443 全部重新 `OPEN`，`HEALTH=healthy`。

## 2. 标准无痛切换四步法（BCP）

```bash
# 1. 先在一次性容器里校验新配置（绝对不碰在线容器）
docker run --rm --user 10001:10001 -v "$NEW_REL/runtime:/config:ro" -v "$CERTS:/certs:ro" \
  "$IMAGE" -t -d /tmp/mihomo -f /config/server.yaml

# 2. 先布防 180s 独立死人回滚定时器
systemd-run --unit=proxy-deadman --on-active=180 /bin/bash "$MAINT/rollback.sh"

# 3. 切换操作必须脱离 SSH 执行，避免中途 SIGHUP
systemd-run --unit=proxy-swap --on-active=2 /bin/bash "$MAINT/swap.sh"

# 4. 外部客户端逐节点探活 + SSH 验证 HEALTH=healthy 后，再撤销定时器并写 active.json
systemctl stop proxy-deadman.timer
```

## 3. 订阅文件原子发布规范

公开订阅采用“同目录临时文件 + `chown 10001:10001` + `chmod 400` + `mv -f` 原子覆盖”——Caddy `file_server` 无需重启，旧文件完整备份于 `backup/*.orig`，随时 1 秒无痛回滚。

## 4. 必备管理通道冗余

- 通道 1：常规 SSH（ED25519、`StrictHostKeyChecking=yes`）。
- 通道 2：云厂商带外控制台（如 Linode Weblish/LISH），即使 VPN、Docker 与 SSH 全部中断仍可接管。

## 5. 安全加固勘误（2026-12-25 ACL 审稿复核，#178–#186）

1. **互斥与边界竞态（#178, #179）**：`swap.sh` 与 `rollback.sh` 须共用全局排他 `flock` 锁并在 `rollback.sh` 首步清理未结束的切换进程树；撤防时除 `systemctl stop proxy-deadman.timer` 外，须校验 `proxy-deadman.service` 未被激活/运行，严禁账实分裂。
2. **高丢包窗口与幂等清理（#180, #183, #184）**：`systemd-run` 建议附带 `--collect` 并在布防前执行 `reset-failed`，布防后断言定时器处于 `active` 态；在 `254 ms / 25%` 丢包下对 17 节点串行探活易超 `180 s`，应放宽至 `360–600 s` 并改用有界并发探活；回滚脚本须幂等清理半创建残留容器并配置重试。
3. **预检、原子发布与管理面解耦（#181, #182, #185, #186）**：临时容器 `-t` 不校验宿主机端口冲突，上线前须比对宿主机监听表；临时订阅文件应设 `umask 077` 在非公开暂存目录写入，再按 Caddy 运行进程身份赋 `0440`/属主并立即做本地 `HTTP 200` 自检；备份应使用至少 5 个带时间戳/摘要的不可变版本槽而非单槽 `*.orig`；运维端须将服务器 SSH 管理端口/地址置顶设为物理接口 `DIRECT,no-resolve` 以彻底解耦代理容器自举。
