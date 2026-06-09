# QQ Bot QR 码登录与个人助理功能设计

日期: 2026-06-09 | 状态: 已确认

---

## 1. 概述

为 Snapshot Pi 的 QQ Bot 功能实现完整的启动→扫码登录→AI 对话闭环，使 Bot 成为用户的专属 QQ 私人助理，具备收集整理群聊信息的能力。

## 2. 架构总览

```
前端 QQBotCard ←─HTTP──→ Backend(:3000) ←─WS──→ NapCat Core
                          │                        │
                          └──HTTP──→ NapCat WebUI(:6099)
                                        └── QR码 / 登录状态
```

数据流：
1. 前端点击启动 → 后端检查/安装 NapCat Shell → 启动 napcat.bat
2. NapCat 启动 WebUI 并连接后端 WebSocket
3. 后端从 NapCat WebUI 获取 QR 码 → 前端展示
4. 手机 QQ 扫码登录 → WebSocket 通知后端 → 状态更新为已登录
5. QQ 消息 → NapCat → WebSocket → 后端 → ownerId 校验 → AI 处理 → 回复

## 3. 模块设计

### 3.1 NapCat 启动修复

**文件：** `backend/src/server.ts` — `POST /api/qq/start`

启动流程改为：
1. 检查 `napcat/node.exe` 是否存在
2. 不存在 → 执行 `scripts/install-napcat.ps1` 下载 NapCat Shell v4.18.4
3. 存在 → initQQAdapter（创建 WS 服务端 port 3001）
4. spawn `napcat/napcat.bat`，捕获 stderr 用于错误反馈
5. 轮询 `http://127.0.0.1:6099` 直到 NapCat WebUI 就绪
6. 返回 `{ success: true, stage: "waiting_login" }`

### 3.2 QR 码登录

**后端新增 API：**

- `GET /api/qq/qrcode` — 从 NapCat WebUI 获取 QR 码图片 URL/Base64
- `GET /api/qq/login-status` — 查询当前登录状态

**前端 QQBotCard 状态机：**

```
STOPPED → INSTALLING → WAITING_SCAN ↔ SCANNED → LOGGED_IN
              │              │                        │
              ▼              ▼                        ▼
          安装NapCat     展示QR码+提示扫码        显示昵称+在线状态
          Shell套件      自动过期刷新             隐藏QR码区域
```

### 3.3 权限控制

**文件：** `qq-bot-config.json` 新增：

```json
{
  "ownerId": 0,
  "ownerOnly": true
}
```

ownerId 首次登录成功后自动填入。

消息响应规则：

| 场景 | 行为 |
|------|------|
| 私聊 - owner | 全部响应，走 AI 对话 |
| 私聊 - 其他人 | 忽略 |
| 群聊 - owner @bot 或触发词 | 响应 |
| 群聊 - 其他人 | 不响应任何消息 |
| 群聊 - 静默监听 | 记录所有已授权群聊消息到本地 |

### 3.4 知识库集成

**文件：** `backend/src/qq-chat-refiner.ts`（已有，需增强）

- 所有群聊和私聊消息通过 QQ Logger 写入 `knowledge_bases/default/inbox/qq-logs/`
- 消息按日期和群号归档为 JSONL 格式
- ChatRefiner 持续从聊天中提取知识点生成 Wiki 卡片

### 3.5 信息收集指令

**文件：** `backend/src/qq-adapter.ts` — QQAIService.handleCommand

所有指令仅在私聊中响应 owner：

| 指令 | 功能 |
|------|------|
| `/help` | 显示所有可用指令 |
| `/collect [群号]` | 整理指定群的近期讨论要点 |
| `/summary [群号]` | 总结指定群最近一周的讨论主题 |
| `/find <关键词>` | 在所有已记录的群聊中搜索 |
| `/daily` | 生成今日所有群聊的消息摘要 |
| `/stop-collect [群号]` | 停止收集指定群的消息 |

## 4. 涉及文件

| 文件 | 改动 |
|------|------|
| `frontend/src/components/QQBotCard.tsx` | 重写 UI：QR 码展示、状态机、错误提示 |
| `backend/src/server.ts` | 重写 `/api/qq/start`，新增 `/api/qq/qrcode`、`/api/qq/login-status` |
| `backend/src/qq-adapter.ts` | ownerId 权限检查、新增指令处理、私聊 AI 对话增强 |
| `qq-bot-config.json` | 新增 `ownerId`、`ownerOnly` 字段 |
| `napcat/config/napcat.json` | 如需要调整日志级别 |

## 5. 非功能性需求

- 启动超时处理：NapCat 下载超时 60s，WebUI 就绪等待最多 30s
- QR 码自动刷新：QR 码过期后（~120s）前端自动重新获取
- 错误反馈：启动失败时返回具体错误信息到前端展示
- 日志：所有 NapCat 启动/登录事件通过 qq-logger 记录

## 6. 风险与限制

- NapCat Shell 需从 GitHub 下载（~60MB），网络不佳时可能失败
- QQ 平台限制：Bot 作为独立账号加入群聊后，对群成员可见
- 同一群内不建议多个 Bot，会造成干扰
