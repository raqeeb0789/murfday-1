# Game Master Agent Startup Script for Windows PowerShell

Write-Host "🎮 Starting D&D Game Master Agent..." -ForegroundColor Cyan
Write-Host "===================================" -ForegroundColor Cyan

# Check if we're in the backend directory
if (-not (Test-Path "pyproject.toml")) {
    Write-Host "❌ Error: pyproject.toml not found. Please run this script from the backend directory." -ForegroundColor Red
    exit 1
}

# Check if virtual environment exists
if (-not (Test-Path ".venv")) {
    Write-Host "❌ Virtual environment not found." -ForegroundColor Red
    Write-Host "Run the following commands first:" -ForegroundColor Yellow
    Write-Host "  python -m venv .venv" -ForegroundColor Yellow
    Write-Host "  .\.venv\Scripts\Activate.ps1" -ForegroundColor Yellow
    exit 1
}

# Activate virtual environment if not already active
if ([string]::IsNullOrEmpty($env:VIRTUAL_ENV)) {
    Write-Host "⚠️  Activating virtual environment..." -ForegroundColor Yellow
    & ".\.venv\Scripts\Activate.ps1"
}

# Download required models
Write-Host "📥 Ensuring models are downloaded..." -ForegroundColor Cyan
python src/agent.py download-files 2>$null

# Display environment info
Write-Host "🎭 Launching Game Master Agent..." -ForegroundColor Cyan
Write-Host "" -ForegroundColor Cyan
Write-Host "Environment Configuration:" -ForegroundColor Yellow
Write-Host "  LIVEKIT_URL: $env:LIVEKIT_URL" -ForegroundColor Gray
if ($env:LIVEKIT_API_KEY) {
    $apiKeyPreview = $env:LIVEKIT_API_KEY.Substring(0, [Math]::Min(10, $env:LIVEKIT_API_KEY.Length)) + "***"
    Write-Host "  LIVEKIT_API_KEY: $apiKeyPreview" -ForegroundColor Gray
}
Write-Host ""

# Start the agent
Write-Host "Starting agent process..." -ForegroundColor Green
python src/day8_voice_game_master.py dev
