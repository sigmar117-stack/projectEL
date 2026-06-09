// Use Windows API to get real short path (bypassing console encoding)
const { execSync } = require('child_process');
const path = require('path');
const fs = require('fs');

const projectDir = 'E:\\EL赛\\projectEL';
const napcatDir = path.join(projectDir, 'napcat');

// Method 1: dir /x shows short names
const cmd1 = `cmd /c dir /x "${projectDir}"`;
const out1 = execSync(cmd1, { encoding: 'buffer' });
// The short name is shown for the parent

// Method 2: Use fs.realpathSync with a temp file to get short path
// On Windows, we can use PowerShell but with output redirection to file
const psScript = `
$fso = New-Object -ComObject Scripting.FileSystemObject
$short = $fso.GetFolder('${projectDir}').ShortPath
$short | Out-File -FilePath '${projectDir}\\shortpath.txt' -Encoding ASCII
`;
fs.writeFileSync(path.join(projectDir, 'getshort.ps1'), psScript, 'utf-8');

execSync('powershell -NoProfile -ExecutionPolicy Bypass -File "' + path.join(projectDir, 'getshort.ps1') + '"', { encoding: 'buffer' });

const shortPath = fs.readFileSync(path.join(projectDir, 'shortpath.txt'), 'utf-8').trim();
console.log('Short path for project:', shortPath);

// Get short path for napcat dir too
fs.writeFileSync(path.join(projectDir, 'getshort2.ps1'), `
$fso = New-Object -ComObject Scripting.FileSystemObject
$short = $fso.GetFolder('${napcatDir}').ShortPath
$short | Out-File -FilePath '${projectDir}\\shortpath2.txt' -Encoding ASCII
`, 'utf-8');

execSync('powershell -NoProfile -ExecutionPolicy Bypass -File "' + path.join(projectDir, 'getshort2.ps1') + '"', { encoding: 'buffer' });

const shortNapcat = fs.readFileSync(path.join(projectDir, 'shortpath2.txt'), 'utf-8').trim();
console.log('Short path for napcat:', shortNapcat);

// Cleanup
fs.unlinkSync(path.join(projectDir, 'getshort.ps1'));
fs.unlinkSync(path.join(projectDir, 'shortpath.txt'));
fs.unlinkSync(path.join(projectDir, 'getshort2.ps1'));
fs.unlinkSync(path.join(projectDir, 'shortpath2.txt'));
