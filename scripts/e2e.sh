#!/usr/bin/env bash
# Luồng kiểm thử tự động đầu-cuối: dựng 2 server với DB mới -> unit/API -> e2e trình duyệt -> tấn công -> tổng kết.
# Dùng: ./scripts/e2e.sh   (cần dataset ở data/dataset; Playwright + Chromium cho e2e: pip install playwright && playwright install chromium)
set -u
cd "$(dirname "$0")/.."
TMP=$(mktemp -d); PORT_UI=${PORT_UI:-8180}; PORT_ADV=${PORT_ADV:-8181}; PORT_R2=${PORT_R2:-8182}; RC=0
cleanup(){ kill $P1 $P2 $P3 2>/dev/null; rm -rf "$TMP"; }; trap cleanup EXIT
export TRUENET_LLM=off
TRUENET_DB=$TMP/ui.db  python -m uvicorn app.main:app --port $PORT_UI  >$TMP/ui.log 2>&1 & P1=$!
TRUENET_DB=$TMP/adv.db python -m uvicorn app.main:app --port $PORT_ADV >$TMP/adv.log 2>&1 & P2=$!
TRUENET_DB=$TMP/r2.db  python -m uvicorn app.main:app --port $PORT_R2  >$TMP/r2.log 2>&1 & P3=$!
echo "== 1/4 Unit + API (pipeline 2.400 đơn, quy tắc Phụ lục A, phân quyền, maker-checker, verifier)"
python -m pytest tests/test_engine.py tests/test_api.py tests/test_connect.py -q || RC=1
for p in $PORT_UI $PORT_ADV $PORT_R2; do for i in $(seq 1 120); do curl -sf localhost:$p/api/health >/dev/null && break; sleep 1; done; done
echo "== 2/4 E2E trình duyệt (4 tình huống trình diễn, đồng ý, cô lập)"
TRUENET_URL=http://localhost:$PORT_UI python -m pytest tests/e2e -q -p no:cacheprovider || RC=1
echo "== 3/4 Kiểm thử tấn công (race condition, rò rỉ PII, vượt quyền, verifier)"
TRUENET_URL=http://localhost:$PORT_ADV python -m pytest tests/test_adversarial.py -q -p no:cacheprovider || RC=1
echo "== 3b/4 QA vòng 2 (thao tác đồng thời ở mọi trạng thái, fuzz verifier, rò rỉ qua tóm tắt RM)"
TRUENET_URL=http://localhost:$PORT_R2 TRUENET_DB=$TMP/r2.db python -m pytest tests/test_round2.py -q -p no:cacheprovider || RC=1
echo "== 4/4 Tổng kết pipeline"
curl -s -H 'X-User-Id: admin-01' localhost:$PORT_UI/api/runs/latest | python -c "import json,sys;r=json.load(sys.stdin);s=r['summary'];print(f\"{s['orders']} đơn · {s['exceptions']} ngoại lệ · {s['in_transit']} đang về · thiếu {s['short']:,}đ · giữ thừa {s['excess']:,}đ · {len(s['by_code'])} mã\")"
[ $RC -eq 0 ] && echo "KẾT QUẢ: TẤT CẢ ĐẠT" || echo "KẾT QUẢ: CÓ LỖI"
exit $RC
