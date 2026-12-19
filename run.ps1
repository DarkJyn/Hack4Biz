# TrueNet - chạy trên Windows PowerShell:  .\run.ps1
# Yêu cầu: Python 3.10+. Dữ liệu: giải nén gói dataset vào data\dataset (hoặc đặt biến TRUENET_DATASET).
$ErrorActionPreference = "Stop"
if (-not (Test-Path ".venv")) { python -m venv .venv }
.\.venv\Scripts\python -m pip install -q -r requirements.txt
if (-not (Test-Path "data\dataset\data\sales_orders.csv")) {
  $zip = Get-ChildItem -Path "..","." -Filter "*dataset*.zip" -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($zip) { Expand-Archive -Force $zip.FullName "data\_unzip"; Move-Item -Force "data\_unzip\ai-merchant-revenue-assurance" "data\dataset"; Remove-Item -Recurse "data\_unzip" }
  else { Write-Error "Không tìm thấy dữ liệu. Giải nén gói dataset vào data\dataset" }
}
Write-Host "Mở http://localhost:8000 (lần đầu mất ~20 giây để chạy pipeline trên 2.400 đơn)"
.\.venv\Scripts\python -m uvicorn app.main:app --port 8000
