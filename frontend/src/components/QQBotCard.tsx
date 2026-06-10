import React, { useEffect, useState, useCallback, useRef } from 'react';
import { Bot, Wifi, WifiOff, Zap, Trophy, TrendingUp, BookOpen, RefreshCw, Play, Square, QrCode } from 'lucide-react';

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
  status: 'stopped' | 'installing' | 'waiting_scan' | 'scanned' | 'logged_in' | 'error';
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

export default function QQBotCard() {
  const [status, setStatus] = useState<QQStatus | null>(null);
  const [report, setReport] = useState<WeeklyReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  // 登录流程状态
  const [loginStatus, setLoginStatus] = useState<LoginStatusResponse>({ status: 'stopped' });
  const [qrCode, setQrCode] = useState<string>('');
  const qrCodeRef = useRef('');
  const qrLoadingRef = useRef(false);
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
        // login-status 响应中也可能带有 QR 码，优先使用
        if (data.qrcodeBase64 && !qrCodeRef.current) {
          qrCodeRef.current = data.qrcodeBase64;
          setQrCode(data.qrcodeBase64);
        }
        if (data.status === 'logged_in') {
          setError(null);
          // 停止 QR 轮询
          if (qrPollRef.current) {
            clearInterval(qrPollRef.current);
            qrPollRef.current = null;
          }
          fetchStatus();
        }
      }
    } catch {
      // backend not available
    }
  }, [fetchStatus]);

  const fetchQRCode = useCallback(async () => {
    if (qrLoadingRef.current) return;
    qrLoadingRef.current = true;
    try {
      const res = await fetch(`${API_BASE}/qrcode`);
      if (res.ok) {
        const data: QRCodeResponse = await res.json();
        if (data.qrcodeBase64) {
          qrCodeRef.current = data.qrcodeBase64;
          setQrCode(data.qrcodeBase64);
        } else if (data.qrcodeUrl) {
          qrCodeRef.current = data.qrcodeUrl;
          setQrCode(data.qrcodeUrl);
        }
      }
    } catch {
      // ignore — NapCat WebUI may not be ready yet
    }
    qrLoadingRef.current = false;
  }, []);

  const fetchData = useCallback(async () => {
    setError(null);
    await Promise.all([fetchStatus(), fetchReport(), fetchLoginStatus()]);
    setLoading(false);
  }, [fetchStatus, fetchReport, fetchLoginStatus]);

  const startService = async (mode: 'qrcode' | 'quick' = 'qrcode') => {
    setActionLoading(true);
    setError(null);
    setLoginStatus({ status: 'installing' });
    try {
      const res = await fetch(`${API_BASE}/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode }),
      });
      const data = await res.json();
      if (data.success) {
        setLoginStatus({ status: data.stage || 'waiting_scan' });
        // 开始轮询登录状态
        if (loginPollRef.current) clearInterval(loginPollRef.current);
        loginPollRef.current = setInterval(fetchLoginStatus, 3000);
        // 开始轮询 QR 码
        if (qrPollRef.current) clearInterval(qrPollRef.current);
        qrPollRef.current = setInterval(fetchQRCode, 15000);
        // 立即获取 QR 码
        fetchQRCode();
      } else {
        setError(data.error || '启动失败');
        setLoginStatus({ status: 'error', error: data.error });
      }
    } catch (err: any) {
      setError(`启动请求失败: ${err.message}`);
      setLoginStatus({ status: 'error', error: err.message });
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
        setLoginStatus({ status: 'stopped' });
        setQrCode('');
        qrCodeRef.current = '';
        qrLoadingRef.current = false;
        if (loginPollRef.current) { clearInterval(loginPollRef.current); loginPollRef.current = null; }
        if (qrPollRef.current) { clearInterval(qrPollRef.current); qrPollRef.current = null; }
      }
    } catch {
      // ignore
    }
    setActionLoading(false);
    fetchData();
  };

  const isRunning = loginStatus.status === 'installing' || loginStatus.status === 'waiting_scan' || loginStatus.status === 'scanned' || loginStatus.status === 'logged_in';
  const hasOnlineAccount = loginStatus.status === 'logged_in' && status?.accounts?.some((a) => a.online);
  const isInstalling = loginStatus.status === 'installing' || actionLoading;

  useEffect(() => {
    fetchData();
    const statusInterval = setInterval(fetchData, 30000);
    return () => {
      clearInterval(statusInterval);
      if (loginPollRef.current) clearInterval(loginPollRef.current);
      if (qrPollRef.current) clearInterval(qrPollRef.current);
    };
  }, [fetchData]);

  const toggleSection = (section: string) => {
    setExpanded((prev) => (prev === section ? null : section));
  };

  return (
    <div
      style={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        backgroundColor: '#0c0c0c',
        border: '3px solid #222222',
        boxShadow: '4px 4px 0px #000000',
        fontFamily: 'var(--font-mono), monospace',
        fontSize: '12px',
        color: '#cccccc',
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: '10px 14px',
          borderBottom: '2px solid #222222',
          backgroundColor: '#000000',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexShrink: 0,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Bot size={16} style={{ color: 'var(--accent)' }} />
          <span style={{ color: '#ffffff', fontWeight: 700, fontSize: '13px' }}>
            QQ Bot 监控
          </span>
          {hasOnlineAccount && (
            <span
              style={{
                width: '8px',
                height: '8px',
                borderRadius: '50%',
                backgroundColor: '#22c55e',
                display: 'inline-block',
              }}
            />
          )}
        </div>
        <div style={{ display: 'flex', gap: '6px' }}>
          {isInstalling ? (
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
                gap: '6px',
                opacity: 0.7,
              }}
              title="正在启动..."
            >
              <span style={{
                display: 'inline-block',
                width: '10px',
                height: '10px',
                border: '2px solid #f59e0b',
                borderTopColor: 'transparent',
                borderRadius: '50%',
                animation: 'spin 0.8s linear infinite',
              }} /> 启动中...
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
            <>
              <button
                onClick={() => startService('qrcode')}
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
                title="扫码登录"
              >
                <QrCode size={10} /> 扫码
              </button>
              <button
                onClick={() => startService('quick')}
                disabled={actionLoading}
                style={{
                  background: 'none',
                  border: '1px solid #f59e0b',
                  color: '#f59e0b',
                  cursor: actionLoading ? 'not-allowed' : 'pointer',
                  padding: '2px 8px',
                  fontSize: '11px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  opacity: actionLoading ? 0.5 : 1,
                }}
                title="快速登录（需要先正常登录过 QQ）"
              >
                <Play size={10} fill="#f59e0b" /> 快速登录
              </button>
            </>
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
      </div>

      {/* Content */}
      <div style={{ flex: 1, overflow: 'auto', padding: '10px 14px' }}>
        {loading && (
          <div style={{ textAlign: 'center', padding: '20px', color: '#666666' }}>
            加载中...
          </div>
        )}

        {/* Installing State */}
        {loginStatus.status === 'installing' && (
          <div
            style={{
              padding: '14px',
              backgroundColor: 'rgba(245,158,11,0.08)',
              border: '1px solid #f59e0b',
              color: '#f59e0b',
              marginBottom: '10px',
              textAlign: 'center',
              fontSize: '12px',
            }}
          >
            <div style={{
              display: 'inline-block',
              width: '16px',
              height: '16px',
              border: '2px solid #f59e0b',
              borderTopColor: 'transparent',
              borderRadius: '50%',
              animation: 'spin 0.8s linear infinite',
              marginBottom: '8px',
              verticalAlign: 'middle',
              marginRight: '8px',
            }} />
            正在启动 QQ 和 NapCat 服务...
          </div>
        )}

        {/* QR Code Section */}
        {(loginStatus.status === 'waiting_scan' || loginStatus.status === 'scanned') && (
          <div
            style={{
              padding: '12px',
              backgroundColor: 'rgba(34,197,94,0.06)',
              border: '1px solid #22c55e',
              marginBottom: '10px',
              textAlign: 'center',
            }}
          >
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '6px',
              marginBottom: '10px',
            }}>
              <QrCode size={16} style={{ color: '#22c55e' }} />
              <span style={{ color: '#22c55e', fontWeight: 600, fontSize: '12px' }}>
                {loginStatus.status === 'scanned'
                  ? '✅ 扫码成功！请在手机上确认登录'
                  : '请用手机 QQ 扫描二维码登录'}
              </span>
            </div>

            {qrCode ? (
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  padding: '8px',
                  backgroundColor: '#ffffff',
                  borderRadius: '4px',
                  maxWidth: '200px',
                  margin: '0 auto',
                }}
              >
                <img
                  src={qrCode.startsWith('data:') ? qrCode : `data:image/png;base64,${qrCode}`}
                  alt="QQ Login QR Code"
                  style={{ width: '184px', height: '184px', imageRendering: 'pixelated' }}
                  onError={(e) => {
                    const target = e.target as HTMLImageElement;
                    if (qrCode.startsWith('http')) {
                      target.src = qrCode;
                    } else {
                      target.style.display = 'none';
                    }
                  }}
                />
              </div>
            ) : (
              <div style={{ color: '#888888', fontSize: '11px', padding: '12px' }}>
                {qrLoadingRef.current ? (
                  <>
                    <div style={{
                      display: 'inline-block',
                      width: '12px',
                      height: '12px',
                      border: '2px solid #888888',
                      borderTopColor: 'transparent',
                      borderRadius: '50%',
                      animation: 'spin 0.8s linear infinite',
                      verticalAlign: 'middle',
                      marginRight: '6px',
                    }} />
                    正在获取二维码...
                  </>
                ) : (
                  <div>
                    <div style={{ marginBottom: '6px' }}>等待二维码...</div>
                    <div style={{ fontSize: '10px', color: '#666' }}>
                      如持续无二维码，请检查：
                      <br/>1. QQ 登录窗口是否弹出（直接扫码）
                      <br/>2. 后端控制台 [NapCat] / [QQ:QR] 日志
                    </div>
                    <button
                      onClick={(e) => { e.stopPropagation(); fetchQRCode(); }}
                      style={{
                        marginTop: '8px',
                        background: '#1a1a1a',
                        border: '1px solid #444',
                        color: '#aaa',
                        cursor: 'pointer',
                        padding: '2px 10px',
                        fontSize: '10px',
                      }}
                    >
                      手动重试获取二维码
                    </button>
                  </div>
                )}
              </div>
            )}

            <div style={{ fontSize: '10px', color: '#666666', marginTop: '8px' }}>
              {loginStatus.status === 'scanned'
                ? '请查看手机 QQ 并确认登录'
                : '打开手机 QQ → 右上角 + → 扫一扫'}
            </div>
          </div>
        )}

        {/* Logged In State */}
        {loginStatus.status === 'logged_in' && hasOnlineAccount && (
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
            <span>
              已登录: {loginStatus.nickname || status?.accounts?.[0]?.nickname || 'QQ用户'}
              {' '}({loginStatus.selfId || status?.accounts?.[0]?.selfId || ''})
            </span>
          </div>
        )}

        {/* Plain "waiting for login" when QQ server is running but no QR yet */}
        {isRunning && loginStatus.status !== 'waiting_scan' && loginStatus.status !== 'scanned' && loginStatus.status !== 'logged_in' && loginStatus.status !== 'installing' && (
          <div
            style={{
              padding: '10px',
              backgroundColor: 'rgba(34,197,94,0.1)',
              border: '1px solid #22c55e',
              color: '#22c55e',
              marginBottom: '10px',
              fontSize: '11px',
            }}
          >
            正在等待 QQ 登录...
          </div>
        )}

        {/* Error State */}
        {loginStatus.status === 'error' && (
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
            <div style={{ fontWeight: 600, marginBottom: '4px' }}>❌ 启动失败</div>
            <div>{loginStatus.error || error || '未知错误'}</div>
            <div style={{ marginTop: '6px', fontSize: '10px', color: '#888888' }}>
              排查建议: 1) 检查网络连接 2) 可尝试手动运行 scripts/install-napcat.ps1
            </div>
          </div>
        )}

        {/* General error (non-login related) */}
        {error && loginStatus.status !== 'error' && (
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

        {/* Connection Status */}
        <SectionHeader
          icon={<Wifi size={12} />}
          label="连接状态"
          expanded={expanded === 'status'}
          onToggle={() => toggleSection('status')}
        />
        {expanded === 'status' && (
          <div style={{ marginBottom: '10px' }}>
            {!status?.accounts?.length ? (
              <div style={{ color: '#666666', padding: '6px 0' }}>无已配置的 QQ 账号连接</div>
            ) : (
              status.accounts.map((acc) => (
                <div
                  key={acc.selfId}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '6px 0',
                    borderBottom: '1px solid #1a1a1a',
                  }}
                >
                  {acc.online ? (
                    <Wifi size={12} style={{ color: '#22c55e' }} />
                  ) : (
                    <WifiOff size={12} style={{ color: '#ef4444' }} />
                  )}
                  <span style={{ color: '#ffffff' }}>{acc.selfId}</span>
                  <span style={{ fontSize: '10px', color: acc.online ? '#22c55e' : '#ef4444' }}>
                    {acc.online ? '在线' : '离线'}
                  </span>
                  {acc.nickname && (
                    <span style={{ fontSize: '10px', color: '#888888' }}>({acc.nickname})</span>
                  )}
                </div>
              ))
            )}
          </div>
        )}

        {/* Quiz Stats */}
        <SectionHeader
          icon={<Zap size={12} />}
          label="答题统计"
          expanded={expanded === 'quiz'}
          onToggle={() => toggleSection('quiz')}
          badge={report ? `${report.totalCheckins}次` : undefined}
        />
        {expanded === 'quiz' && report && (
          <div style={{ marginBottom: '10px' }}>
            <div style={{ color: '#888888', marginBottom: '4px' }}>
              知识库: {report.totalCards} 卡片 | 近{report.periodDays}天答题: {report.totalCheckins}次
            </div>
            {report.checkinTrends.length > 0 && (
              <TrendMiniChart data={report.checkinTrends} />
            )}
          </div>
        )}

        {/* Leaderboard */}
        <SectionHeader
          icon={<Trophy size={12} />}
          label="活跃排行"
          expanded={expanded === 'leaderboard'}
          onToggle={() => toggleSection('leaderboard')}
        />
        {expanded === 'leaderboard' && report && (
          <div style={{ marginBottom: '10px' }}>
            {report.leaderboard.length === 0 ? (
              <div style={{ color: '#666666', padding: '6px 0' }}>暂无答题记录</div>
            ) : (
              report.leaderboard.slice(0, 5).map((entry, i) => (
                <div
                  key={entry.userId}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    padding: '3px 0',
                    borderBottom: '1px solid #1a1a1a',
                    fontSize: '11px',
                  }}
                >
                  <span>
                    {i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : `${i + 1}.`}
                    {' '}QQ{entry.userId}
                  </span>
                  <span style={{ color: 'var(--accent)' }}>
                    {entry.totalXp}XP ({entry.accuracy}%)
                  </span>
                </div>
              ))
            )}
          </div>
        )}

        {/* Weak Concepts */}
        <SectionHeader
          icon={<BookOpen size={12} />}
          label="薄弱知识点"
          expanded={expanded === 'weak'}
          onToggle={() => toggleSection('weak')}
        />
        {expanded === 'weak' && report && (
          <div style={{ marginBottom: '10px' }}>
            {report.weakestConcepts.length === 0 ? (
              <div style={{ color: '#666666', padding: '6px 0' }}>暂无数据</div>
            ) : (
              report.weakestConcepts.map((c) => (
                <div
                  key={c.title}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    padding: '3px 0',
                    borderBottom: '1px solid #1a1a1a',
                    fontSize: '11px',
                  }}
                >
                  <span style={{ color: '#dddddd' }}>{c.title}</span>
                  <span style={{ color: '#ff9955' }}>置信度 {c.confidence}</span>
                </div>
              ))
            )}
          </div>
        )}

        {/* High-frequency Topics */}
        <SectionHeader
          icon={<TrendingUp size={12} />}
          label="热门话题"
          expanded={expanded === 'topics'}
          onToggle={() => toggleSection('topics')}
        />
        {expanded === 'topics' && report && (
          <div style={{ marginBottom: '10px' }}>
            {report.highFrequencyTopics.length === 0 ? (
              <div style={{ color: '#666666', padding: '6px 0' }}>暂无数据</div>
            ) : (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                {report.highFrequencyTopics.map((t) => (
                  <span
                    key={t.tag}
                    style={{
                      backgroundColor: '#1a1a1a',
                      border: '1px solid #333333',
                      padding: '2px 8px',
                      fontSize: '10px',
                      color: 'var(--secondary)',
                    }}
                  >
                    #{t.tag} ({t.count})
                  </span>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Footer */}
      <div
        style={{
          padding: '8px 14px',
          borderTop: '2px solid #222222',
          fontSize: '10px',
          color: '#555555',
          display: 'flex',
          justifyContent: 'space-between',
          flexShrink: 0,
        }}
      >
        <span>自动刷新 (30s)</span>
        {report && <span>更新于 {new Date(report.generatedAt).toLocaleTimeString()}</span>}
      </div>
    </div>
  );
}

// ─── 子组件 ──────────────────────────────────────────────────────────

function SectionHeader({
  icon,
  label,
  expanded,
  onToggle,
  badge,
}: {
  icon: React.ReactNode;
  label: string;
  expanded: boolean;
  onToggle: () => void;
  badge?: string;
}) {
  return (
    <div
      onClick={onToggle}
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        padding: '6px 4px',
        cursor: 'pointer',
        borderBottom: expanded ? '1px solid var(--accent)' : '1px solid transparent',
        marginBottom: expanded ? '4px' : '0',
        transition: 'border-color 0.15s',
      }}
    >
      <span style={{ color: '#888888', transition: 'transform 0.15s', transform: expanded ? 'rotate(90deg)' : 'none' }}>
        ▸
      </span>
      <span style={{ color: '#aaaaaa' }}>{icon}</span>
      <span style={{ color: '#cccccc', fontWeight: 600 }}>{label}</span>
      {badge && <span style={{ fontSize: '10px', color: '#888888', marginLeft: 'auto' }}>{badge}</span>}
    </div>
  );
}

function TrendMiniChart({ data }: { data: { date: string; totalAttempts: number; correctAttempts: number }[] }) {
  const maxVal = Math.max(1, ...data.map((d) => d.totalAttempts));
  return (
    <div style={{ display: 'flex', alignItems: 'flex-end', gap: '3px', height: '40px', padding: '4px 0' }}>
      {data.map((d) => {
        const h = Math.max(2, Math.round((d.totalAttempts / maxVal) * 36));
        return (
          <div
            key={d.date}
            style={{
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: '2px',
            }}
            title={`${d.date}: ${d.totalAttempts}次 (正确${d.correctAttempts})`}
          >
            <div
              style={{
                width: '100%',
                height: `${h}px`,
                backgroundColor: d.correctAttempts > 0 ? 'var(--accent)' : '#333333',
                border: '1px solid #222222',
              }}
            />
            <span style={{ fontSize: '8px', color: '#555555' }}>
              {d.date.slice(5)}
            </span>
          </div>
        );
      })}
    </div>
  );
}
