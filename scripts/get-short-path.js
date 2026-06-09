const { execSync } = require('child_process');
const fs = require('fs');

// Find the EL? directory on E: drive
const dirs = fs.readdirSync('E:/');
const el = dirs.find(d => d.startsWith('EL'));
console.log('Found EL dir:', el);

// Get short path using cmd
const fullPath = 'E:\\' + el;
console.log('Full path:', fullPath);

const cmd = `cmd /c "for %i in ("${fullPath}") do @echo %~si"`;
console.log('Running:', cmd);
try {
  const short = execSync(cmd, { encoding: 'utf-8', windowsHide: true });
  console.log('Short path:', short.trim());
} catch(e) {
  console.log('Error:', e.message);
}
