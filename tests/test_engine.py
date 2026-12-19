"""Lõi tất định: Phụ lục A, 3 tình huống bắt buộc, bất biến an toàn."""
import pandas as pd, pytest
from app.config import DATASET_DIR
from app.engine import Engine, add_bd, next_bd
import datetime as dt

@pytest.fixture(scope='module')
def df():
    return Engine(str(DATASET_DIR)).run().set_index('order_id')

def test_calendar_holiday_and_weekend():
    assert next_bd(dt.date(2026, 9, 1)) == dt.date(2026, 9, 3)      # 02/09 là ngày lễ sandbox
    assert next_bd(dt.date(2026, 11, 20)) == dt.date(2026, 11, 23)  # thứ Sáu -> thứ Hai
    assert add_bd(dt.date(2026, 11, 23), 7) == dt.date(2026, 12, 2)

def test_practice_set_50_of_50(df):
    ps = pd.read_csv(DATASET_DIR / 'practice_set' / 'practice_t2_payouts.csv')
    bad = []
    for _, r in ps.iterrows():
        e = df.loc[r.order_id]
        n_ok = (pd.isna(r.contractual_net_vnd) and pd.isna(e.contractual_net)) or r.contractual_net_vnd == e.contractual_net
        d_ok = (pd.isna(r.expected_payout_date) and e.expected_payout_date is None) or r.expected_payout_date == e.expected_payout_date
        if not (n_ok and d_ok): bad.append(r.order_id)
    assert not bad, bad

@pytest.mark.parametrize('oid,code,exposure,owner', [
    ('ORD-00047', 'COD_NOT_REMITTED', 418460, 'carrier_ops'),
    ('ORD-00373', 'DUPLICATE_CAPTURE', -922807, 'payment_ops'),
    ('ORD-02186', 'IN_TRANSIT', 0, ''),
])
def test_mandatory_situations(df, oid, code, exposure, owner):
    e = df.loc[oid]
    assert (e.root_cause, e.exposure, e.owner) == (code, exposure, owner)

def test_02186_dates(df):
    e = df.loc['ORD-02186']
    assert e.expected_payout_date == '2026-12-02' and e.grace_until == '2026-12-03'

def test_every_order_classified_with_known_code(df):
    from app.config import DATASET_DIR as D
    codes = set(pd.read_csv(D / 'reference' / 'root_causes.csv').root_cause_code)
    assert len(df) == 2400 and set(df.root_cause) <= codes
    assert len(set(df.root_cause)) == 22            # đủ 22 mã được dùng

def test_money_in_transit_never_a_loss(df):
    assert (df[df.root_cause == 'IN_TRANSIT'].exposure == 0).all()
    assert (df[df.root_cause == 'IN_TRANSIT'].tier == 4).all()

def test_accounting_only_cases_have_zero_exposure(df):
    assert (df[df.loss_stage == 'accounting'].exposure == 0).all()

def test_no_unexplained_money_difference_in_none(df):
    assert not any(len(f) for f in df[df.root_cause == 'NONE']['flags'])

def test_customer_money_first(df):
    assert set(df[df.tier == 0].root_cause) == {'DUPLICATE_CAPTURE', 'CANCEL_NOT_REFUNDED', 'CHARGEBACK'}
    assert (df[df.root_cause.isin(['DUPLICATE_CAPTURE', 'CANCEL_NOT_REFUNDED'])].exposure < 0).all()

def test_second_approver_rules(df):
    big = df[(df.exposure.abs() > 1_000_000) & ~df.action_type.isin(['wait', 'none'])]
    assert all(any(a['level'] == 2 for a in ap['approvers']) for ap in big.approval)
    books = df[df.action_type.isin(['book_correction', 'refund'])]
    assert all(any(a['level'] == 2 for a in ap['approvers']) for ap in books.approval)
