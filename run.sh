#!/usr/bin/env bash
# TrueNet - macOS/Linux:  ./run.sh
set -e
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate && pip install -q -r requirements.txt
if [ ! -f data/dataset/data/sales_orders.csv ]; then
  ZIP=$(ls ../*dataset*.zip ./*dataset*.zip 2>/dev/null | head -1)
  [ -n "$ZIP" ] || { echo "Không tìm thấy dữ liệu: giải nén gói dataset vào data/dataset"; exit 1; }
  mkdir -p data/_unzip && unzip -q -o "$ZIP" -d data/_unzip && mv data/_unzip/ai-merchant-revenue-assurance data/dataset && rm -rf data/_unzip
fi
echo "Mở http://localhost:8000 (lần đầu mất ~20 giây để chạy pipeline trên 2.400 đơn)"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
