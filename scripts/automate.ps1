# Sentient Alpha - Automation Wrapper
param (
    [string]$Task = "Default Automation Task"
)

Write-Host "🚀 Launching Hive Mind Protocol..." -ForegroundColor Cyan

# 1. Prepare Environment
if (!(Test-Path ".agent/signals")) {
    New-Item -ItemType Directory -Force -Path ".agent/signals" | Out-Null
}

# 1. Check for Instructions
if (!(Test-Path "claude_instructions.md")) {
    Write-Host "❌ No 'claude_instructions.md' found. Ask Antigravity to create a plan first." -ForegroundColor Red
    exit
}

# 2. Prepare Clipboard (The Payload)
$instructions = Get-Content "claude_instructions.md" -Raw
if ([string]::IsNullOrWhiteSpace($instructions)) {
    Write-Host "⚠️ Instructions file is empty." -ForegroundColor Yellow
    exit
}
Set-Clipboard $instructions
Write-Host "📋 Instructions copied to clipboard." -ForegroundColor Cyan

# 3. Launch Claude Code (The Agent)
# We use cmd /k to set a predictable window title and keep it open
Write-Host "🚀 Launching Claude Code (Automated Mode)..." -ForegroundColor Magenta
$process = Start-Process -FilePath "cmd" -ArgumentList "/k title Claude-Automated && claude --dangerously-skip-permissions" -PassThru

# 4. The Ghost in the Machine (Input Injection)
Write-Host "⏳ Waiting for Claude to initialize..." -ForegroundColor Cyan
Start-Sleep -Seconds 5

$wshell = New-Object -ComObject wscript.shell
$success = $wshell.AppActivate("Claude-Automated")

if ($success) {
    Write-Host "✅ Target Acquired. Injecting payload..." -ForegroundColor Green
    Start-Sleep -Milliseconds 500
    # Paste the clipboard content
    $wshell.SendKeys("^v")
    Start-Sleep -Milliseconds 500
    # Hit Enter to execute
    $wshell.SendKeys("{ENTER}")
    
    Write-Host "🎉 Handoff Complete. Claude is now executing your plan." -ForegroundColor Green
}
else {
    Write-Host "❌ Failed to focus Claude window. Please paste manually." -ForegroundColor Red
}
