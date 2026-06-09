// Extract NapCat Shell zip — run via: node scripts/extract-napcat.js
const { spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs-extra');

async function main() {
  const napcatDir = path.join(__dirname, '..', 'napcat');
  const zipPath = path.join(napcatDir, 'napcat-shell.zip');

  console.log('Napcat dir:', napcatDir);

  // Check if already installed
  const nodeExe = path.join(napcatDir, 'node.exe');
  if (await fs.pathExists(nodeExe)) {
    console.log('node.exe already exists — nothing to do.');
    return;
  }

  // Download if zip doesn't exist
  if (!(await fs.pathExists(zipPath))) {
    console.log('Downloading NapCat Shell v4.18.4...');
    const urls = [
      'https://gh-proxy.com/https://github.com/NapNeko/NapCatQQ/releases/download/v4.18.4/NapCat.Shell.zip',
      'https://github.com/NapNeko/NapCatQQ/releases/download/v4.18.4/NapCat.Shell.zip',
    ];
    let downloaded = false;
    for (const url of urls) {
      try {
        console.log('  Trying:', url);
        const resp = await fetch(url, { signal: AbortSignal.timeout(120000) });
        if (!resp.ok) { console.log('  HTTP', resp.status); continue; }
        const buf = Buffer.from(await resp.arrayBuffer());
        await fs.writeFile(zipPath, buf);
        console.log('  Downloaded', buf.length, 'bytes');
        downloaded = true;
        break;
      } catch (e) {
        console.log('  Error:', e.message);
      }
    }
    if (!downloaded) {
      console.error('Download failed from all URLs.');
      process.exit(1);
    }
  } else {
    console.log('Using existing zip:', zipPath);
  }

  // Extract using Windows built-in tar (bsdtar) — avoids PowerShell Chinese-path issues
  console.log('Extracting...');
  const result = spawnSync('C:\\Windows\\System32\\tar.exe', [
    '-xf', zipPath,
    '-C', napcatDir,
  ], { encoding: 'utf-8', timeout: 60000 });

  console.log('tar exit:', result.status);
  if (result.stderr) console.log('Stderr:', result.stderr.slice(0, 500));

  // If node.exe is inside NapCat.Shell subfolder, move it up
  const shellDir = path.join(napcatDir, 'NapCat.Shell');
  if (await fs.pathExists(shellDir)) {
    console.log('Moving files from NapCat.Shell/ up...');
    const files = await fs.readdir(shellDir);
    for (const f of files) {
      await fs.move(path.join(shellDir, f), path.join(napcatDir, f), { overwrite: true });
    }
    await fs.remove(shellDir);
  }

  // Verify
  if (await fs.pathExists(nodeExe)) {
    console.log('SUCCESS: node.exe installed!');
    // Cleanup zip
    await fs.remove(zipPath).catch(() => {});
  } else {
    console.error('FAILED: node.exe not found after extraction.');
    const topFiles = (await fs.readdir(napcatDir)).filter(f => !f.startsWith('.')).join(', ');
    console.error('napcat dir contains:', topFiles);
    process.exit(1);
  }
}

main().catch(err => { console.error(err); process.exit(1); });
