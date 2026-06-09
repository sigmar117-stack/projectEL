# QQ Bot QR 码登录与个人助理 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现 QQ Bot 完整的启动→扫码登录→AI 对话闭环，Bot 成为用户专属私人助理

**Architecture:** 后端通过 NapCat Shell（node.exe + napcat.mjs 独立模式）启动 NapCat，NapCat WebUI(:6099) 提供 QR 码登录，后端代理 QR 码到前端展示，登录后 NapCat 通过 WebSocket(:3001) 连接后端 qq-adapter 进行 AI 对话

**Tech Stack:** React (frontend QQBotCard), Express (backend API), NapCatQQ Shell v4.18.4, OneBot v11 WebSocket

---

### Task 1: 更新 qq-bot-config.json 配置

**Files:**
- Modify: `qq-bot-config.json`

- [ ] **Step 1: 新增 ownerId 和 ownerOnly 字段**

```json
{
  "enabled": true,
  "qqPath": "",
  "wsPath": "/qq/ws",
  "accessToken": "",
  "dedicatedPresetId": "qq-tutor",
  "ownerId": 0,
  "ownerOnly": true,
  "maxGroupContextMessages": 20,
  "rateLimit": {
    "maxMessages": 5,
    "windowSeconds": 10
  },
  "triggerKeywords": [
    "@bot",
    "/ai",
    "/ask"
  ],
  "quiz": {
    "enabled": true,
    "questionsPerRound": 3,
    "xpPerGrade": {
      "0": 0,
      "1": 1,
      "2": 3,
      "3": 5,
      "4": 10
    }
  },
  "rendering": {
    "formulaImageWidth": 800,
    "maxMessageLength": 1500,
    "messageChunkOverlap": 100
  },
  "groupSync": {
    "enabled": true,
    "allowedGroupIds": []
  }
}
```

- [ ] **Step 2: 提交**

```bash
git add qq-bot-config.json
git commit -m "feat: add ownerId and ownerOnly fields to QQ bot config"
```

---

### Task 2: 重写后端 QQ 启动端点 + QR 码/登录状态 API

**Files:**
- Modify: `backend/src/server.ts`（/api/qq/start、/api/qq/stop 以及新增 /api/qq/qrcode、/api/qq/login-status）
- Reference: `scripts/install-napcat.ps1`（已存在）

- [ ] **Step 1: 新增导入和工具函数**

在 `backend/src/server.ts` 文件顶部附近，`import { spawn, type ChildProcess } from "child_process";` 之后，新增：

```typescript
import { spawnSync } from "child_process";

// NapCat WebUI 地址
const NAPCAT_WEBUI_URL = "http://127.0.0.1:6099";
const NAPCAT_WEBUI_TOKEN = "237e749a";
```

在 `startServer()` 函数体顶部区域（`let napcatProcess: ChildProcess | null = null;` 之后），新增：

```typescript
let qqLoginStatus: {
  status: "stopped" | "installing" | "waiting_scan" | "scanned" | "logged_in" | "error";
  qrcodeUrl?: string;
  nickname?: string;
  selfId?: number;
  error?: string;
} = { status: "stopped" };
```

- [ ] **Step 2: 新增 NapCat Shell 检查与安装函数**

在 `startServer()` 函数体内（`let qqLoginStatus` 之后）新增：

```typescript
async function ensureNapCatShell(): Promise<{ ok: boolean; error?: string }> {
  const nodeExePath = path.join(workspaceCwd, "napcat", "node.exe");
  if (await fs.pathExists(nodeExePath)) {
    console.log("[QQ] NapCat Shell node.exe found");
    return { ok: true };
  }

  console.log("[QQ] NapCat Shell not found, downloading...");
  qqLoginStatus = { status: "installing" };

  const installScript = path.join(workspaceCwd, "scripts", "install-napcat.ps1");
  if (!(await fs.pathExists(installScript))) {
    return { ok: false, error: "安装脚本 scripts/install-napcat.ps1 不存在" };
  }

  try {
    const result = spawnSync("powershell", [
      "-NoProfile",
      "-ExecutionPolicy", "Bypass",
      "-File", installScript
    ], {
      cwd: workspaceCwd,
      timeout: 120000, // 2分钟超时
      encoding: "utf-8",
    });

    if (result.error) {
      return { ok: false, error: `NapCat Shell 安装失败: ${result.error.message}` };
    }
    if (result.status !== 0) {
      return { ok: false, error: `NapCat Shell 安装失败 (exit code ${result.status}): ${result.stderr || result.stdout}` };
    }

    if (!(await fs.pathExists(nodeExePath))) {
      return { ok: false, error: "NapCat Shell 安装完成但未找到 node.exe" };
    }

    console.log("[QQ] NapCat Shell installed successfully");
    return { ok: true };
  } catch (err: any) {
    return { ok: false, error: `NapCat Shell 安装异常: ${err.message}` };
  }
}

async function waitForNapCatWebUI(maxWaitMs: number = 30000): Promise<boolean> {
  const startTime = Date.now();
  while (Date.now() - startTime < maxWaitMs) {
    try {
      const resp = await fetch(`${NAPCAT_WEBUI_URL}/api/auth/status`, {
        signal: AbortSignal.timeout(3000),
      });
      if (resp.ok || resp.status === 401 || resp.status === 403) {
        // 任何响应都说明服务已启动
        return true;
      }
    } catch {
      // 连接被拒绝，继续等待
    }
    await new Promise((r) => setTimeout(r, 1500));
  }
  return false;
}
```

- [ ] **Step 3: 重写 POST /api/qq/start**

替换现有的 `app.post('/api/qq/start', ...)` 整个处理函数：

```typescript
app.post('/api/qq/start', async (_req, res) => {
  try {
    if (getQQServer()) {
      return res.json({ success: true, message: 'QQ 服务已在运行中', stage: 'logged_in' });
    }

    if (!qqConfig) {
      return res.status(400).json({ success: false, error: '未找到 qq-bot-config.json 配置文件' });
    }

    // Step 1: 确保 NapCat Shell 已安装
    qqLoginStatus = { status: "installing" };
    const shellResult = await ensureNapCatShell();
    if (!shellResult.ok) {
      qqLoginStatus = { status: "error", error: shellResult.error };
      return res.status(500).json({ success: false, error: shellResult.error, stage: 'error' });
    }

    // Step 2: 初始化 QQ WebSocket 适配器
    if (!getQQServer()) {
      initQQAdapter(httpServer, getOrCreateSession, io, qqConfig, kbService, workspaceCwd);
    }

    // Step 3: 启动 NapCat
    const napcatBatPath = path.join(workspaceCwd, 'napcat', 'napcat.bat');
    if (!(await fs.pathExists(napcatBatPath))) {
      qqLoginStatus = { status: "error", error: '未找到 napcat.bat' };
      return res.status(400).json({ success: false, error: '未找到 napcat.bat', stage: 'error' });
    }

    // Kill 已有 NapCat 进程（如果有残留）
    try {
      spawnSync('taskkill', ['/F', '/IM', 'node.exe', '/FI', 'WINDOWTITLE eq NapCat*'], { stdio: 'ignore' });
    } catch { /* ignore */ }

    const napcatDir = path.dirname(napcatBatPath);
    const nodeExePath = path.join(napcatDir, 'node.exe');

    napcatProcess = spawn(nodeExePath, ['./index.js'], {
      cwd: napcatDir,
      shell: true,
      stdio: ['ignore', 'pipe', 'pipe'],
    });

    let startupError = '';
    napcatProcess.stderr?.on('data', (data: Buffer) => {
      startupError += data.toString();
      if (startupError.length > 2000) startupError = startupError.slice(-1000);
    });

    napcatProcess.on('error', (err) => {
      console.error('[QQ] NapCat spawn error:', err.message);
      startupError = err.message;
    });

    napcatProcess.on('exit', (code) => {
      console.log(`[QQ] NapCat exited with code ${code}`);
      if (napcatProcess) napcatProcess = null;
    });

    console.log('[QQ] NapCat spawned via node.exe (standalone mode)');

    // Step 4: 等待 NapCat WebUI 就绪
    qqLoginStatus = { status: "waiting_scan" };
    const webuiReady = await waitForNapCatWebUI(30000);
    if (!webuiReady) {
      const errMsg = startupError
        ? `NapCat 启动失败: ${startupError.slice(0, 300)}`
        : 'NapCat WebUI 启动超时（30s），请检查 napcat 目录下的 node.exe 是否完整';
      qqLoginStatus = { status: "error", error: errMsg };
      return res.status(500).json({ success: false, error: errMsg, stage: 'error' });
    }

    // Step 5: 尝试获取 QR 码
    try {
      const qrcodeResp = await fetch(`${NAPCAT_WEBUI_URL}/api/auth/getQRCode`, {
        headers: { 'Authorization': `Bearer ${NAPCAT_WEBUI_TOKEN}` },
        signal: AbortSignal.timeout(5000),
      });
      if (qrcodeResp.ok) {
        const qrData = await qrcodeResp.json();
        qqLoginStatus.qrcodeUrl = qrData?.qrcodeUrl || qrData?.url || '';
      }
    } catch (err) {
      console.warn('[QQ] Failed to fetch initial QR code from NapCat WebUI:', err);
    }

    // 写配置
    qqConfig.enabled = true;
    await fs.writeJson(qqConfigPath, qqConfig, { spaces: 2 });

    res.json({
      success: true,
      message: 'QQ 服务已启动，等待扫码登录',
      stage: 'waiting_scan',
    });
  } catch (err: any) {
    qqLoginStatus = { status: "error", error: err.message };
    res.status(500).json({ success: false, error: err.message, stage: 'error' });
  }
});
```

- [ ] **Step 4: 新增 GET /api/qq/qrcode**

在 `/api/qq/start` 路由之后新增：

```typescript
app.get('/api/qq/qrcode', async (_req, res) => {
  try {
    const resp = await fetch(`${NAPCAT_WEBUI_URL}/api/auth/getQRCode`, {
      headers: { 'Authorization': `Bearer ${NAPCAT_WEBUI_TOKEN}` },
      signal: AbortSignal.timeout(5000),
    });
    if (!resp.ok) {
      return res.status(502).json({ error: '无法获取 QR 码', status: resp.status });
    }
    const data = await resp.json();
    res.json({
      qrcodeUrl: data?.qrcodeUrl || data?.url || '',
      qrcodeBase64: data?.qrcodeBase64 || data?.base64 || data?.image || '',
      message: data?.message || '',
    });
  } catch (err: any) {
    res.status(502).json({ error: `获取 QR 码失败: ${err.message}` });
  }
});
```

- [ ] **Step 5: 新增 GET /api/qq/login-status**

在 `/api/qq/qrcode` 之后新增：

```typescript
app.get('/api/qq/login-status', async (_req, res) => {
  try {
    // 1. 检查 WebSocket 连接状态
    const server = getQQServer();
    if (server) {
      const status = server.getStatus();
      const onlineAccount = status.accounts.find((a: any) => a.online);
      if (onlineAccount) {
        // 已登录
        qqLoginStatus = {
          status: "logged_in",
          selfId: onlineAccount.selfId,
          nickname: onlineAccount.nickname,
        };

        // 自动回填 ownerId
        if (qqConfig && (!qqConfig.ownerId || qqConfig.ownerId === 0) && onlineAccount.selfId) {
          qqConfig.ownerId = onlineAccount.selfId;
          await fs.writeJson(qqConfigPath, qqConfig, { spaces: 2 });
          console.log(`[QQ] Auto-set ownerId to ${onlineAccount.selfId}`);
        }

        return res.json(qqLoginStatus);
      }
    }

    // 2. 检查 NapCat WebUI 扫描状态
    try {
      const checkResp = await fetch(`${NAPCAT_WEBUI_URL}/api/auth/check`, {
        headers: { 'Authorization': `Bearer ${NAPCAT_WEBUI_TOKEN}` },
        signal: AbortSignal.timeout(3000),
      });
      if (checkResp.ok) {
        const checkData = await checkResp.json();
        if (checkData?.status === 'scanned' || checkData?.scanned) {
          qqLoginStatus = { status: "scanned" };
          return res.json(qqLoginStatus);
        }
      }
    } catch {
      // WebUI 可能不可用
    }

    // 3. 默认：等待扫码
    if (qqLoginStatus.status === "installing" || qqLoginStatus.status === "stopped" || qqLoginStatus.status === "error") {
      // 保持当前状态
    } else {
      qqLoginStatus = { status: "waiting_scan" };
    }
    res.json(qqLoginStatus);
  } catch (err: any) {
    res.status(500).json({ status: "error", error: err.message });
  }
});
```

- [ ] **Step 6: 重写 POST /api/qq/stop** 处理 napcatProcess 清理

替换现有 `POST /api/qq/stop` 中 kill napcatProcess 的部分：

```typescript
app.post('/api/qq/stop', async (_req, res) => {
  try {
    stopQQAdapter();

    // Kill NapCat node.exe 进程
    if (napcatProcess) {
      try {
        spawnSync('taskkill', ['/PID', String(napcatProcess.pid), '/T', '/F'], { stdio: 'ignore' });
      } catch {
        // ignore
      }
      napcatProcess = null;
    }

    // 额外清理：kill 所有 NapCat 相关 node 进程
    try {
      spawnSync('taskkill', ['/F', '/IM', 'node.exe', '/FI', 'MEMUSAGE gt 50000'], { stdio: 'ignore' });
    } catch { /* ignore */ }

    if (qqConfig) {
      qqConfig.enabled = false;
      qqConfig.ownerId = 0;
      await fs.writeJson(qqConfigPath, qqConfig, { spaces: 2 });
    }

    qqLoginStatus = { status: "stopped" };

    res.json({ success: true, message: 'QQ 服务已停止' });
  } catch (err: any) {
    res.status(500).json({ success: false, error: err.message });
  }
});
```

- [ ] **Step 7: 提交**

```bash
git add backend/src/server.ts
git commit -m "feat: rewrite QQ start/stop endpoints, add QR code and login-status APIs"
```

---

### Task 3: QQ 适配器权限控制 + 信息收集指令

**Files:**
- Modify: `backend/src/qq-adapter.ts`

- [ ] **Step 1: 在 QQAIService 构造函数中存储 ownerId**

在 `QQAIService` 类中，`constructor` 之后，`config` 属性存储引用。在 `handlePrivateMessage` 和 `handleGroupMessage` 方法中添加 ownerId 检查。

在 `QQAIService` 类属性声明区域（`private sessionLocks` 之后）新增：

```typescript
private ownerId: number = 0;
```

在构造函数末尾新增：

```typescript
this.ownerId = config.ownerId || 0;
```

新增辅助方法（在 `isQuizActive` 之前）：

```typescript
private isOwner(userId: number): boolean {
  if (!this.config.ownerOnly) return true;
  if (this.ownerId === 0) return true; // 未配置 ownerId 时放行所有（兼容旧配置）
  return userId === this.ownerId;
}

updateOwnerId(ownerId: number): void {
  this.ownerId = ownerId;
}
```

- [ ] **Step 2: 在 handlePrivateMessage 中添加 owner 检查**

在 `handlePrivateMessage` 方法开头（`const text = sanitizeInput(...)` 之前），新增：

```typescript
// Owner-only 检查：私聊仅响应 owner
if (!this.isOwner(event.user_id)) {
  getQQLogger().debug('message',
    `Private message from non-owner ${event.user_id} ignored`,
    { userId: event.user_id },
  );
  return;
}
```

- [ ] **Step 3: 在 handleGroupMessage 中添加 owner 检查**

在 `handleGroupMessage` 方法中，`const isCmd = cleanText.startsWith('/');` 之后，新增：

```typescript
// Owner-only 检查：群聊仅响应 owner
if (!this.isOwner(event.user_id)) {
  getQQLogger().debug('message',
    `Group message from non-owner ${event.user_id} in group ${event.group_id} ignored`,
    { userId: event.user_id, groupId: event.group_id },
  );
  return;
}
```

注意：消息**记录**（`addMessageToContext`）应该在 owner 检查之前保留，这样即使不是 owner 的消息也会被静默记录。

调整 `handleGroupMessage` 中 `addMessageToContext` 的位置，使其在 owner 检查之前：

```typescript
// 添加到群上下文（无论是否为 owner，都静默记录）
this.addMessageToContext(groupId, userId, event.sender?.nickname || `User${userId}`, text);

// 异步触发知识提取
this.maybeRefineContext(conn.selfId!, groupId);

// Owner-only 检查
if (!this.isOwner(event.user_id)) {
  return;
}

// ... 后续代码不变 ...
```

- [ ] **Step 4: 新增信息收集命令处理**

在 `handleCommand` 方法中 `switch (cmd)` 块内新增以下 case：

```typescript
case '/collect': {
  const targetGroupId = parts[1] ? parseInt(parts[1]) : (groupId || 0);
  if (targetGroupId > 0) {
    const ctx = this.getGroupContext(targetGroupId);
    if (ctx.recentMessages.length === 0) {
      response = `📭 群 ${targetGroupId} 暂无缓存的聊天记录。`;
    } else {
      const sessionId = this.getSessionId(selfId);
      const session = await this.getOrCreateSession(sessionId, this.config.dedicatedPresetId);
      this.activeSessions.set(sessionId, session);

      const msgList = ctx.recentMessages.slice(-30).map(m =>
        `[${new Date(m.timestamp).toLocaleTimeString()}] ${m.nickname}: ${m.text}`
      ).join('\n');

      const prompt = `请分析以下群聊记录，整理出讨论要点：
---
${msgList}
---
请用中文回复，格式：
📋 **群聊讨论要点整理**
1. **话题1**: 简述
2. **话题2**: 简述
...`;

      try {
        response = await this.collectResponse(session, sessionId, prompt);
        if (!response) response = '⚠️ 整理失败，请稍后重试。';
      } catch (err) {
        response = `⚠️ 整理出错: ${String(err).slice(0, 100)}`;
      }
    }
  } else {
    response = '⚠️ 请指定群号: /collect <群号>';
  }
  break;
}

case '/summary': {
  const targetGroupId = parts[1] ? parseInt(parts[1]) : (groupId || 0);
  if (targetGroupId > 0) {
    const ctx = this.getGroupContext(targetGroupId);
    if (ctx.recentMessages.length === 0) {
      response = `📭 群 ${targetGroupId} 暂无聊天记录缓存。`;
    } else {
      const sessionId = this.getSessionId(selfId);
      const session = await this.getOrCreateSession(sessionId, this.config.dedicatedPresetId);
      this.activeSessions.set(sessionId, session);

      const msgList = ctx.recentMessages.slice(-50).map(m =>
        `[${new Date(m.timestamp).toLocaleTimeString()}] ${m.nickname}: ${m.text}`
      ).join('\n');

      const prompt = `请对以下群聊记录进行周度总结：
---
${msgList}
---
请用中文回复，格式：
📊 **群聊本周总结**
- **活跃成员**: ...
- **主要话题**: ...
- **重要决策/结论**: ...
- **待办事项**: ...`;

      try {
        response = await this.collectResponse(session, sessionId, prompt);
        if (!response) response = '⚠️ 总结失败，请稍后重试。';
      } catch (err) {
        response = `⚠️ 总结出错: ${String(err).slice(0, 100)}`;
      }
    }
  } else {
    response = '⚠️ 请指定群号: /summary <群号>';
  }
  break;
}

case '/find': {
  const keyword = parts.slice(1).join(' ');
  if (!keyword) {
    response = '⚠️ 请指定搜索关键词: /find <关键词>';
  } else {
    // 在所有群上下文中搜索
    const matches: { groupId: number; nickname: string; text: string; time: string }[] = [];
    for (const [gid, ctx] of this.groupContexts) {
      for (const msg of ctx.recentMessages) {
        if (msg.text.toLowerCase().includes(keyword.toLowerCase())) {
          matches.push({
            groupId: gid,
            nickname: msg.nickname,
            text: msg.text.slice(0, 100),
            time: new Date(msg.timestamp).toLocaleString(),
          });
        }
      }
    }

    if (matches.length === 0) {
      response = `🔍 在所有已缓存的群聊记录中未找到 "${keyword}"。`;
    } else {
      const lines = matches.slice(0, 10).map(m =>
        `📌 [群${m.groupId}] ${m.nickname} (${m.time}):\n   ${m.text}`
      );
      response = `🔍 找到 ${matches.length} 条关于 "${keyword}" 的记录：\n\n${lines.join('\n\n')}`;
    }
  }
  break;
}

case '/daily': {
  const today = new Date().toDateString();
  const allMessages: string[] = [];

  for (const [gid, ctx] of this.groupContexts) {
    const todayMsgs = ctx.recentMessages.filter(m => new Date(m.timestamp).toDateString() === today);
    if (todayMsgs.length > 0) {
      allMessages.push(`\n── 群 ${gid} (${todayMsgs.length}条) ──`);
      for (const m of todayMsgs.slice(-15)) {
        allMessages.push(`[${new Date(m.timestamp).toLocaleTimeString()}] ${m.nickname}: ${m.text.slice(0, 80)}`);
      }
    }
  }

  if (allMessages.length === 0) {
    response = '📭 今日暂无群聊记录。';
  } else {
    const sessionId = this.getSessionId(selfId);
    const session = await this.getOrCreateSession(sessionId, this.config.dedicatedPresetId);
    this.activeSessions.set(sessionId, session);

    const prompt = `请为以下今日群聊消息生成摘要：
${allMessages.join('\n')}
---
请用中文回复，简要概述今日各群的主要讨论内容。`;

    try {
      response = await this.collectResponse(session, sessionId, prompt);
      if (!response) response = '⚠️ 生成摘要失败。';
    } catch (err) {
      response = `⚠️ 生成出错: ${String(err).slice(0, 100)}`;
    }
  }
  break;
}

case '/stop-collect': {
  const targetGroupId = parts[1] ? parseInt(parts[1]) : (groupId || 0);
  if (targetGroupId > 0) {
    this.groupContexts.delete(targetGroupId);
    response = `⏹️ 已停止收集并清除群 ${targetGroupId} 的本地消息缓存。`;
  } else {
    response = '⚠️ 请指定群号: /stop-collect <群号>';
  }
  break;
}
```

- [ ] **Step 5: 增强 /help 命令**

替换 `handleCommand` 中现有的 `/help` case：

```typescript
case '/help':
  response = `🤖 **QQ 私人助理 · 可用命令**

📋 **信息整理**
/collect <群号>  - 整理指定群的近期讨论要点
/summary <群号>  - 总结指定群的本周讨论
/find <关键词>   - 在所有群聊中搜索关键词
/daily            - 生成今日所有群聊摘要
/stop-collect <群号> - 停止收集指定群消息

📝 **学习测验** (仅群聊)
/quiz-start       - 开始知识测验
/quiz-stop        - 终止测验
/quiz-stats       - 查看测验统计

💬 直接发送消息即可与我自由对话！`;
  break;
```

- [ ] **Step 6: 提交**

```bash
git add backend/src/qq-adapter.ts
git commit -m "feat: add owner-only permission control and info collection commands"
```

---

### Task 4: 重写前端 QQBotCard 组件

**Files:**
- Modify: `frontend/src/components/QQBotCard.tsx`

- [ ] **Step 1: 新增类型定义和状态**

替换文件顶部的 interface 定义和组件初始状态。保留 `API_BASE` 常量，替换所有 interface 和组件函数体：

```typescript
import React, { useEffect, useState, useCallback, useRef } from 'react';
import { Bot, Wifi, WifiOff, Zap, Trophy, TrendingUp, BookOpen, RefreshCw, Play, Square, QrCode, Loader2 } from 'lucide-react';

const API_BASE = 'http://localhost:3000/api/qq';

interface QQAccount {
  selfId: number;
  nickname: string;
  connectedAt: number;
  online: boolean;
}

interface QQStatus {
  initialized: boolean;
  running: boolean;
  accounts: QQAccount[];
}

interface WeeklyReport {
  generatedAt: string;
  periodDays: number;
  highFrequencyTopics: { tag: string; count: number }[];
  weakestConcepts: { title: string; confidence: number }[];
  leaderboard: { userId: number; totalXp: number; correct: number; total: number; accuracy: number }[];
  checkinTrends: { date: string; totalAttempts: number; correctAttempts: number }[];
  totalCards: number;
  totalCheckins: number;
}

interface LoginStatusResponse {
  status: "stopped" | "installing" | "waiting_scan" | "scanned" | "logged_in" | "error";
  qrcodeUrl?: string;
  qrcodeBase64?: string;
  nickname?: string;
  selfId?: number;
  error?: string;
}

interface QRCodeResponse {
  qrcodeUrl?: string;
  qrcodeBase64?: string;
  message?: string;
}
```

- [ ] **Step 2: 重写组件状态和逻辑**

```typescript
export default function QQBotCard() {
  const [status, setStatus] = useState<QQStatus | null>(null);
  const [report, setReport] = useState<WeeklyReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  // 新增: 登录流程状态
  const [loginStatus, setLoginStatus] = useState<LoginStatusResponse>({ status: "stopped" });
  const [qrCode, setQrCode] = useState<string>("");
  const [qrLoading, setQrLoading] = useState(false);
  const loginPollRef = useRef<NodeJS.Timeout | null>(null);
  const qrPollRef = useRef<NodeJS.Timeout | null>(null);

  const fetchStatus = useCallback(async () => {
    try {
      const statusRes = await fetch(`${API_BASE}/status`);
      if (statusRes.ok) setStatus(await statusRes.json());
    } catch {
      // backend not running
    }
  }, []);

  const fetchReport = useCallback(async () => {
    try {
      const reportRes = await fetch(`${API_BASE}/report/weekly`);
      if (reportRes.ok) setReport(await reportRes.json());
    } catch {
      // ignore
    }
  }, []);

  const fetchLoginStatus = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/login-status`);
      if (res.ok) {
        const data: LoginStatusResponse = await res.json();
        setLoginStatus(data);
        if (data.status === "logged_in") {
          setError(null);
          // 停止 QR 轮询
          if (qrPollRef.current) {
            clearInterval(qrPollRef.current);
            qrPollRef.current = null;
          }
          // 同步刷新状态
          fetchStatus();
        }
      }
    } catch {
      // backend not available
    }
  }, [fetchStatus]);

  const fetchQRCode = useCallback(async () => {
    if (qrLoading) return;
    setQrLoading(true);
    try {
      const res = await fetch(`${API_BASE}/qrcode`);
      if (res.ok) {
        const data: QRCodeResponse = await res.json();
        if (data.qrcodeBase64) {
          setQrCode(data.qrcodeBase64);
        } else if (data.qrcodeUrl) {
          setQrCode(data.qrcodeUrl);
        }
      }
    } catch {
      // ignore
    }
    setQrLoading(false);
  }, [qrLoading]);

  const fetchData = useCallback(async () => {
    setError(null);
    await Promise.all([fetchStatus(), fetchReport(), fetchLoginStatus()]);
    setLoading(false);
  }, [fetchStatus, fetchReport, fetchLoginStatus]);

  const startService = async () => {
    setActionLoading(true);
    setError(null);
    setLoginStatus({ status: "installing" });
    try {
      const res = await fetch(`${API_BASE}/start`, { method: 'POST' });
      const data = await res.json();
      if (data.success) {
        setLoginStatus({ status: data.stage || "waiting_scan" });
        // 开始轮询登录状态
        if (loginPollRef.current) clearInterval(loginPollRef.current);
        loginPollRef.current = setInterval(fetchLoginStatus, 3000);
        // 开始轮询 QR 码
        if (qrPollRef.current) clearInterval(qrPollRef.current);
        qrPollRef.current = setInterval(fetchQRCode, 15000); // 每15秒刷新QR
        // 立即获取一次 QR
        fetchQRCode();
      } else {
        setError(data.error || '启动失败');
        setLoginStatus({ status: "error", error: data.error });
      }
    } catch (err: any) {
      setError(`启动请求失败: ${err.message}`);
      setLoginStatus({ status: "error", error: err.message });
    }
    setActionLoading(false);
    fetchData();
  };

  const stopService = async () => {
    setActionLoading(true);
    try {
      const res = await fetch(`${API_BASE}/stop`, { method: 'POST' });
      const data = await res.json();
      if (data.success) {
        setStatus(null);
        setLoginStatus({ status: "stopped" });
        setQrCode("");
        // 停止轮询
        if (loginPollRef.current) { clearInterval(loginPollRef.current); loginPollRef.current = null; }
        if (qrPollRef.current) { clearInterval(qrPollRef.current); qrPollRef.current = null; }
      }
    } catch {
      // ignore
    }
    setActionLoading(false);
    fetchData();
  };

  // 初始化 & 轮询
  useEffect(() => {
    fetchData();
    const statusInterval = setInterval(fetchData, 30000);
    return () => {
      clearInterval(statusInterval);
      if (loginPollRef.current) clearInterval(loginPollRef.current);
      if (qrPollRef.current) clearInterval(qrPollRef.current);
    };
  }, [fetchData]);

  const isRunning = loginStatus.status === "waiting_scan" || loginStatus.status === "scanned" || loginStatus.status === "logged_in";
  const hasOnlineAccount = loginStatus.status === "logged_in" && status?.accounts?.some((a) => a.online);

  const toggleSection = (section: string) => {
    setExpanded((prev) => (prev === section ? null : section));
  };
```

- [ ] **Step 3: 重写 Header 按钮区域**

替换 JSX 中 Header 的按钮部分（`<div style={{ display: 'flex', gap: '6px' }}>` 及其内容）：

```tsx
<div style={{ display: 'flex', gap: '6px' }}>
  {loginStatus.status === "installing" || actionLoading ? (
    <button
      disabled
      style={{
        background: 'none',
        border: '1px solid #f59e0b',
        color: '#f59e0b',
        cursor: 'not-allowed',
        padding: '2px 8px',
        fontSize: '11px',
        display: 'flex',
        alignItems: 'center',
        gap: '4px',
        opacity: 0.7,
      }}
    >
      <Loader2 size={10} style={{ animation: 'spin 1s linear infinite' }} /> 启动中...
    </button>
  ) : isRunning ? (
    <button
      onClick={stopService}
      disabled={actionLoading}
      style={{
        background: 'none',
        border: '1px solid #ef4444',
        color: '#ef4444',
        cursor: actionLoading ? 'not-allowed' : 'pointer',
        padding: '2px 8px',
        fontSize: '11px',
        display: 'flex',
        alignItems: 'center',
        gap: '4px',
        opacity: actionLoading ? 0.5 : 1,
      }}
      title="停止 QQ 服务"
    >
      <Square size={10} fill="#ef4444" /> 停止
    </button>
  ) : (
    <button
      onClick={startService}
      disabled={actionLoading}
      style={{
        background: 'none',
        border: '1px solid #22c55e',
        color: '#22c55e',
        cursor: actionLoading ? 'not-allowed' : 'pointer',
        padding: '2px 8px',
        fontSize: '11px',
        display: 'flex',
        alignItems: 'center',
        gap: '4px',
        opacity: actionLoading ? 0.5 : 1,
      }}
      title="启动 QQ 服务"
    >
      <Play size={10} fill="#22c55e" /> 启动
    </button>
  )}
  <button
    onClick={fetchData}
    style={{
      background: 'none',
      border: '1px solid #333333',
      color: '#888888',
      cursor: 'pointer',
      padding: '2px 6px',
    }}
    title="刷新"
  >
    <RefreshCw size={12} />
  </button>
</div>
```

- [ ] **Step 4: 新增 QR 码展示区域**

在 Content 区域中，`waitingForLogin` 提示之后、连接状态之前，新增：

```tsx
{/* QR Code Login Section */}
{loginStatus.status === "installing" && (
  <div
    style={{
      padding: '16px',
      backgroundColor: 'rgba(245,158,11,0.1)',
      border: '1px solid #f59e0b',
      color: '#f59e0b',
      marginBottom: '10px',
      textAlign: 'center',
      fontSize: '12px',
    }}
  >
    <Loader2 size={16} style={{ animation: 'spin 1s linear infinite', marginBottom: '8px' }} />
    <div>正在下载/启动 NapCat 服务...</div>
    <div style={{ fontSize: '10px', color: '#888888', marginTop: '4px' }}>首次启动约需 1-2 分钟</div>
  </div>
)}

{(loginStatus.status === "waiting_scan" || loginStatus.status === "scanned") && (
  <div
    style={{
      padding: '12px',
      backgroundColor: 'rgba(34,197,94,0.08)',
      border: '1px solid #22c55e',
      marginBottom: '10px',
      textAlign: 'center',
    }}
  >
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', marginBottom: '10px' }}>
      <QrCode size={16} style={{ color: '#22c55e' }} />
      <span style={{ color: '#22c55e', fontWeight: 600, fontSize: '12px' }}>
        {loginStatus.status === "scanned" ? '已在手机上确认，正在登录...' : '请用手机 QQ 扫描二维码登录'}
      </span>
    </div>

    {qrCode ? (
      <div
        style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          padding: '10px',
          backgroundColor: '#ffffff',
          borderRadius: '4px',
          maxWidth: '200px',
          margin: '0 auto',
        }}
      >
        <img
          src={qrCode.startsWith('data:') ? qrCode : `data:image/png;base64,${qrCode}`}
          alt="QQ Login QR Code"
          style={{ width: '180px', height: '180px', imageRendering: 'pixelated' }}
          onError={(e) => {
            // 如果 base64 加载失败，尝试作为 URL
            const target = e.target as HTMLImageElement;
            if (!target.src.startsWith('http')) {
              target.style.display = 'none';
            }
          }}
        />
      </div>
    ) : (
      <div style={{ color: '#888888', fontSize: '11px', padding: '10px' }}>
        {qrLoading ? '正在获取二维码...' : '二维码加载中...'}
      </div>
    )}

    {qrCode && !qrCode.startsWith('data:') && qrCode.startsWith('http') && (
      <div
        style={{
          padding: '8px',
          backgroundColor: '#ffffff',
          borderRadius: '4px',
          maxWidth: '200px',
          margin: '0 auto',
        }}
      >
        <img
          src={qrCode}
          alt="QQ Login QR Code"
          style={{ width: '180px', height: '180px' }}
        />
      </div>
    )}

    <div style={{ fontSize: '10px', color: '#666666', marginTop: '8px' }}>
      {loginStatus.status === "scanned"
        ? '✅ 扫码成功！请在手机上确认登录'
        : '打开手机 QQ → 右上角 + → 扫一扫'}
    </div>
  </div>
)}

{loginStatus.status === "logged_in" && hasOnlineAccount && (
  <div
    style={{
      padding: '10px',
      backgroundColor: 'rgba(34,197,94,0.1)',
      border: '1px solid #22c55e',
      color: '#22c55e',
      marginBottom: '10px',
      fontSize: '12px',
      display: 'flex',
      alignItems: 'center',
      gap: '8px',
    }}
  >
    <Wifi size={12} />
    <span>已登录: {loginStatus.nickname || status?.accounts?.[0]?.nickname || ''} ({loginStatus.selfId || status?.accounts?.[0]?.selfId || ''})</span>
  </div>
)}

{loginStatus.status === "error" && (
  <div
    style={{
      padding: '10px',
      backgroundColor: 'rgba(255,0,0,0.1)',
      border: '1px solid #ff3333',
      color: '#ff6666',
      marginBottom: '10px',
      fontSize: '11px',
      wordBreak: 'break-all',
    }}
  >
    ❌ 启动失败: {loginStatus.error || error || '未知错误'}
    <div style={{ marginTop: '6px', fontSize: '10px', color: '#888888' }}>
      请检查: 1) 网络连接 2) NapCat 是否被防火墙拦截 3) QQ 客户端版本是否 >= 9.9.15
    </div>
  </div>
)}

{error && loginStatus.status !== "error" && (
  <div
    style={{
      padding: '10px',
      backgroundColor: 'rgba(255,0,0,0.1)',
      border: '1px solid #ff3333',
      color: '#ff6666',
      marginBottom: '10px',
    }}
  >
    {error}
  </div>
)}
```

- [ ] **Step 5: 更新 CSS 动画（spin keyframe）**

在 `index.css` 文件末尾或适合位置添加：

```css
@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
```

- [ ] **Step 6: 提交**

```bash
git add frontend/src/components/QQBotCard.tsx frontend/src/index.css
git commit -m "feat: rewrite QQBotCard UI with QR code display and login status machine"
```

---

### Task 5: 端到端测试与验证

- [ ] **Step 1: 验证 NapCat Shell 安装**

```bash
ls -la napcat/node.exe
```
Expected: 文件存在（如果之前运行过 `start.bat` 会自动下载）

如果不存在，手动运行：
```bash
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-napcat.ps1
```

- [ ] **Step 2: 启动后端验证新 API**

```bash
cd backend && npx tsx src/server.ts
```

验证：
```bash
# 启动 QQ
curl -X POST http://localhost:3000/api/qq/start
# 预期: {"success":true,"message":"QQ 服务已启动，等待扫码登录","stage":"waiting_scan"}

# 查看状态
curl http://localhost:3000/api/qq/login-status
# 预期: {"status":"waiting_scan"}

# 获取 QR 码
curl http://localhost:3000/api/qq/qrcode
# 预期: {"qrcodeUrl":"...", "qrcodeBase64":"..."} 或类似
```

- [ ] **Step 3: 启动前端验证 UI**

```bash
cd frontend && npm run dev
```

打开 `http://localhost:5173`，切换到 QQ Bot 卡片，点击"启动"，观察：
1. 按钮变为"启动中..."
2. 显示 QR 码区域
3. 如 NapCat 启动成功，显示二维码
4. 扫码后状态更新为"已登录"

- [ ] **Step 4: 验证权限控制**

- 用 owner QQ 号发私聊消息 → Bot 应回复
- 用其他 QQ 号发私聊 → Bot 不应回复
- 在群聊中 @Bot（owner）→ Bot 应回复
- 在群聊中其他人发消息 → Bot 不应回复

- [ ] **Step 5: 验证信息收集指令**

在私聊中发送测试指令：
```
/help
/collect <群号>
/summary <群号>
/find 关键词
/daily
```

- [ ] **Step 6: 提交**

```bash
git add -A
git commit -m "chore: finalize QQ Bot QR login feature with E2E verification"
```
