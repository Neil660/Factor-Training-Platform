/**
 * 跨平台停止脚本 - 通过端口杀掉占用进程
 * 支持 Windows / Linux / macOS
 */
import { execSync } from 'child_process';
import { existsSync, readFileSync, unlinkSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dirname, '..');
const isWin = process.platform === 'win32';

const PORTS = [
  { name: '后端', port: 3000, pidFile: join(ROOT, '.server.pid') },
  { name: '前端', port: 5173, pidFile: join(ROOT, '.client.pid') },
];

function killByPid(pid) {
  try {
    if (isWin) {
      execSync(`taskkill /F /PID ${pid}`, { stdio: 'ignore' });
    } else {
      execSync(`kill ${pid}`, { stdio: 'ignore' });
    }
    return true;
  } catch {
    return false;
  }
}

function killByPort(port) {
  try {
    if (isWin) {
      const out = execSync(`netstat -ano | findstr :${port} | findstr LISTENING`, { encoding: 'utf8' });
      const pids = [...new Set(out.split('\n').filter(Boolean).map(line => line.trim().split(/\s+/).pop()))];
      for (const pid of pids) {
        if (pid && pid !== '0') {
          execSync(`taskkill /F /PID ${pid}`, { stdio: 'ignore' });
          return pid;
        }
      }
    } else {
      const pid = execSync(`lsof -ti :${port}`, { encoding: 'utf8' }).trim();
      if (pid) {
        execSync(`kill ${pid}`, { stdio: 'ignore' });
        return pid;
      }
    }
  } catch {}
  return null;
}

console.log('========================================');
console.log('  选股模型 StockSelection 一键停止');
console.log('========================================\n');

let stopped = 0;

for (const { name, port, pidFile } of PORTS) {
  let killed = false;

  // 先尝试 PID 文件
  if (existsSync(pidFile)) {
    const pid = readFileSync(pidFile, 'utf8').trim();
    if (killByPid(pid)) {
      console.log(`[${name}] 已停止（PID: ${pid}）`);
      killed = true;
    }
    try { unlinkSync(pidFile); } catch {}
  }

  // 兜底：通过端口查找
  if (!killed) {
    const pid = killByPort(port);
    if (pid) {
      console.log(`[${name}] 已停止（PID: ${pid}，端口 ${port}）`);
      killed = true;
    }
  }

  if (!killed) {
    console.log(`[${name}] 未运行，跳过`);
  } else {
    stopped++;
  }
}

console.log(`\n========================================`);
console.log(`  已停止 ${stopped} 个服务`);
console.log('========================================');
