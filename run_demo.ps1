# Khởi động một lệnh trên Windows, dùng môi trường riêng của đề tài.
param([int]$Port = 8000, [string]$ListenAddress = '127.0.0.1', [switch]$SkipInstall)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv/Scripts/python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Không tạo được môi trường Python.' }
}
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not $SkipInstall) {
    & $python -m pip install -r requirements-runtime.txt
    if ($LASTEXITCODE -ne 0) { throw 'Cài thư viện chưa hoàn tất.' }
}
& $python -m src.prepare_demo
if ($LASTEXITCODE -ne 0) { throw 'Chuẩn bị dữ liệu hoặc mô hình thất bại.' }
& $python -m uvicorn src.api:app --host $ListenAddress --port $Port
