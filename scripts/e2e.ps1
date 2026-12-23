# Luồng kiểm thử tự động đầu-cuối trên Windows:  .\scripts\e2e.ps1  (chạy trong venv đã cài requirements + playwright)
$ErrorActionPreference = "Continue"; Set-Location (Join-Path $PSScriptRoot "..")
$tmp = Join-Path $env:TEMP ("truenet_" + [guid]::NewGuid()); New-Item -ItemType Directory $tmp | Out-Null
$env:TRUENET_LLM = "off"; $rc = 0
$env:TRUENET_DB = "$tmp\ui.db";  $p1 = Start-Process python -ArgumentList "-m uvicorn app.main:app --port 8180" -PassThru -WindowStyle Hidden
$env:TRUENET_DB = "$tmp\adv.db"; $p2 = Start-Process python -ArgumentList "-m uvicorn app.main:app --port 8181" -PassThru -WindowStyle Hidden
Remove-Item Env:TRUENET_DB
Write-Host "== 1/4 Unit + API"; python -m pytest tests/test_engine.py tests/test_api.py tests/test_connect.py -q; if ($LASTEXITCODE) { $rc = 1 }
foreach ($port in 8180, 8181) { for ($i = 0; $i -lt 120; $i++) { try { Invoke-RestMethod "http://localhost:$port/api/health" | Out-Null; break } catch { Start-Sleep 1 } } }
Write-Host "== 2/4 E2E"; $env:TRUENET_URL = "http://localhost:8180"; python -m pytest tests/e2e -q -p no:cacheprovider; if ($LASTEXITCODE) { $rc = 1 }
Write-Host "== 3/4 Tấn công"; $env:TRUENET_URL = "http://localhost:8181"; python -m pytest tests/test_adversarial.py -q -p no:cacheprovider; if ($LASTEXITCODE) { $rc = 1 }
Stop-Process -Id $p1.Id, $p2.Id -Force; Remove-Item -Recurse -Force $tmp
if ($rc -eq 0) { Write-Host "KẾT QUẢ: TẤT CẢ ĐẠT" } else { Write-Host "KẾT QUẢ: CÓ LỖI" }; exit $rc
