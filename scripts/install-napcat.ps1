$ErrorActionPreference = 'Stop'
$zip  = Join-Path $PSScriptRoot '..\napcat.zip'
$dest = Join-Path $PSScriptRoot '..\napcat'
$url_proxy  = 'https://gh-proxy.com/https://github.com/NapNeko/NapCatQQ/releases/download/v4.18.4/NapCat.Shell.zip'
$url_direct = 'https://github.com/NapNeko/NapCatQQ/releases/download/v4.18.4/NapCat.Shell.zip'

Write-Host "[NapCat] Trying gh-proxy download..."
try {
    Invoke-WebRequest -Uri $url_proxy -OutFile $zip -TimeoutSec 45
    Write-Host "[NapCat] Download succeeded via gh-proxy."
} catch {
    Write-Host "[NapCat] gh-proxy failed, falling back to direct GitHub..."
    Invoke-WebRequest -Uri $url_direct -OutFile $zip
    Write-Host "[NapCat] Download succeeded via GitHub."
}

Write-Host "[NapCat] Extracting to $dest ..."
# 先解压到临时目录，避免 Expand-Archive 覆盖已有配置
$tempExtract = Join-Path $env:TEMP "napcat_extract_$([System.IO.Path]::GetRandomFileName())"
Expand-Archive -Path $zip -DestinationPath $tempExtract -Force
Remove-Item $zip

# 如果解压内容在 NapCat.Shell 子文件夹里，移出来
$shellDir = Join-Path $tempExtract 'NapCat.Shell'
if (Test-Path $shellDir) {
    Write-Host "[NapCat] Moving files from NapCat.Shell/ up..."
    Get-ChildItem -Path $shellDir | ForEach-Object {
        $target = Join-Path $dest $_.Name
        if (Test-Path $target) {
            # 保留已有的 config 目录
            if ($_.Name -eq 'config') {
                Write-Host "[NapCat] Preserving existing config directory"
                return
            }
            Remove-Item $target -Recurse -Force -ErrorAction SilentlyContinue
        }
        Move-Item $_.FullName $dest -Force
    }
    Remove-Item $shellDir -Recurse -Force -ErrorAction SilentlyContinue
} else {
    # 直接解压到了临时目录（没有子文件夹）
    Get-ChildItem -Path $tempExtract | ForEach-Object {
        $target = Join-Path $dest $_.Name
        if (Test-Path $target) {
            if ($_.Name -eq 'config') {
                Write-Host "[NapCat] Preserving existing config directory"
                return
            }
            Remove-Item $target -Recurse -Force -ErrorAction SilentlyContinue
        }
        Move-Item $_.FullName $dest -Force
    }
}
Remove-Item $tempExtract -Recurse -Force -ErrorAction SilentlyContinue

# 验证 node.exe 是否到位
if (Test-Path (Join-Path $dest 'node.exe')) {
    Write-Host "[NapCat] Installation complete — node.exe OK!"
} else {
    Write-Host "[NapCat] WARNING: node.exe not found after extraction — injection mode may still work"
}
