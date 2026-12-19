"""Đăng nhập giả lập bằng persona (header X-User-Id) + phân quyền phía server.
Vai trò:
  merchant_owner   chủ cửa hàng: xem, duyệt cấp 2, cấp/thu hồi đồng ý
  chief_accountant kế toán trưởng: duyệt cấp 1 mọi đội, lập đề xuất
  accountant       kế toán viên: đội merchant_finance, lập đề xuất
  ops              nhân viên vận hành: payment_ops, carrier_ops, marketplace_ops, bank_recon, store_ops
  bank_rm          RM VPBank: chỉ số tổng hợp danh mục; chi tiết cửa hàng chỉ khi có đồng ý
  bank_disputes    VPBank xử lý tranh chấp thẻ (bước 'bank' của CHARGEBACK)
  admin            vận hành nền tảng: chạy lại pipeline
"""
import pandas as pd
from fastapi import Header, HTTPException
from .config import DATASET_DIR
OPS_TEAMS = ['payment_ops', 'carrier_ops', 'marketplace_ops', 'bank_recon', 'store_ops']
NAMES = {'MCH-018': ('Chị Hạnh', 'Anh Quân', 'Chị Lan', 'Anh Tuấn'), 'MCH-011': ('Anh Khoa', 'Chị Vy', 'Chị Mai', 'Anh Duy')}
PERSONAS = {}
def _load():
    m = pd.read_csv(DATASET_DIR / 'data' / 'merchants.csv')
    for _, r in m.iterrows():
        mid = r.merchant_id; n = NAMES.get(mid, ('Chủ', 'Kế toán trưởng', 'Kế toán', 'Vận hành'))
        short = r.trade_name
        for key, role, name, teams in [('owner', 'merchant_owner', n[0], []), ('chief', 'chief_accountant', n[1], ['merchant_finance'] + OPS_TEAMS),
                                       ('acct', 'accountant', n[2], ['merchant_finance']), ('ops', 'ops', n[3], OPS_TEAMS)]:
            uid = f'{key}-{mid}'
            PERSONAS[uid] = dict(id=uid, name=f'{name} ({short})', role=role, merchant_id=mid, teams=teams)
    PERSONAS['rm-01'] = dict(id='rm-01', name='Nguyễn Hà (RM VPBank)', role='bank_rm', merchant_id=None, teams=[])
    PERSONAS['disputes-01'] = dict(id='disputes-01', name='Lê Phong (VPBank Disputes)', role='bank_disputes', merchant_id=None, teams=[])
    PERSONAS['admin-01'] = dict(id='admin-01', name='Quản trị nền tảng', role='admin', merchant_id=None, teams=[])
def user(x_user_id: str = Header(None, alias='X-User-Id')):
    if not PERSONAS: _load()
    u = PERSONAS.get(x_user_id or '')
    if not u: raise HTTPException(401, 'Chưa đăng nhập hoặc persona không tồn tại')
    return u
def require_merchant_scope(u, merchant_id):
    """Cô lập tenant: nhân sự cửa hàng chỉ thấy cửa hàng của mình."""
    if u['role'] in ('merchant_owner', 'chief_accountant', 'accountant', 'ops'):
        if u['merchant_id'] != merchant_id: raise HTTPException(403, 'Không có quyền với dữ liệu của cửa hàng khác')
        return 'full'
    if u['role'] == 'bank_disputes': return 'disputes'
    if u['role'] in ('bank_rm', 'admin'): return 'aggregate'
    raise HTTPException(403, 'Không có quyền')
def require_role(u, *roles):
    if u['role'] not in roles: raise HTTPException(403, f"Vai trò {u['role']} không được phép thao tác này")
