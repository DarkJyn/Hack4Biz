"""E2E trình duyệt (Playwright). Cần server đang chạy: TRUENET_URL (mặc định http://localhost:8000).
Chạy: pytest tests/e2e -q   (pip install playwright && playwright install chromium)"""
import os, re, pytest
pw = pytest.importorskip('playwright.sync_api')
URL = os.getenv('TRUENET_URL', 'http://localhost:8000')

@pytest.fixture(scope='module')
def browser():
    with pw.sync_playwright() as p:
        exe = os.getenv('CHROME_PATH')
        b = p.chromium.launch(**({'executable_path': exe} if exe else {})); yield b; b.close()

@pytest.fixture
def page(browser):
    ctx = browser.new_context(viewport={'width': 1280, 'height': 900}); pg = ctx.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.errs = errs
    yield pg; ctx.close()

def login(page, uid):
    page.goto(URL); page.evaluate('sessionStorage.clear()'); page.goto(URL)
    page.click(f'[data-login="{uid}"]') if page.locator(f'[data-login="{uid}"]').count() else page.evaluate(f"sessionStorage.setItem('truenet_user','{uid}');location.reload()")
    page.wait_for_selector('#who:not(:empty)')

def test_money_at_risk_ORD_00047(page):
    login(page, 'owner-MCH-018')
    page.wait_for_selector('#h-title:has-text("đang bị thiếu")')
    page.click('[data-demo="ORD-00047"]'); page.wait_for_selector('#c-title:has-text("ORD-00047")')
    assert '418.460đ' in page.inner_text('#verdict') and page.inner_text('#due') == '14/09'
    page.click('#ai-x'); page.wait_for_selector('#ai-status')
    assert page.get_attribute('#ai-status', 'data-status') == 'verified'
    page.click('#ai-inj'); page.wait_for_selector('#ai-status:has-text("Bộ lọc dữ liệu")')
    assert not page.errs

def test_no_loss_no_chase_ORD_02186(page):
    login(page, 'owner-MCH-018'); page.wait_for_selector('#demos button')
    page.click('[data-demo="ORD-02186"]'); page.wait_for_selector('#c-title:has-text("ORD-02186")')
    assert 'Còn trong hạn' in page.inner_text('#verdict') and page.is_visible('#no-action')
    assert page.inner_text('#due') == '02/12'

def test_customer_money_ORD_00373_two_approvers(page):
    login(page, 'ops-MCH-011'); page.wait_for_selector('#demos button')
    page.click('[data-demo="ORD-00373"]'); page.wait_for_selector('#c-title:has-text("ORD-00373")')
    assert '922.807đ' in page.inner_text('#verdict')
    if page.locator('[data-act="prepare"]').count():
        page.click('[data-act="prepare"]'); page.wait_for_selector('#pstatus:has-text("chờ duyệt cấp 1")')
    if page.locator('[data-act="approve"]').count():
        page.click('[data-act="approve"]'); page.wait_for_selector('#aperr:not(:empty)')
        assert 'Maker-checker' in page.inner_text('#aperr') or 'Duyệt' in page.inner_text('#aperr')

def test_passport_requires_consent(page):
    login(page, 'rm-01'); page.wait_for_selector('#pf tbody tr')
    page.click('tr[data-m="MCH-018"]'); page.wait_for_selector('#b-detail h3')
    assert page.locator('#b-locked').count() == 1
    login(page, 'owner-MCH-018'); page.wait_for_selector('#pass .card')
    if page.locator('#give').count(): page.click('#give'); page.wait_for_selector('#consent-state')
    login(page, 'rm-01'); page.wait_for_selector('#pf tbody tr'); page.click('tr[data-m="MCH-018"]'); page.wait_for_selector('#b-detail #verified')
    assert '80.000.000đ' in page.inner_text('#b-detail')       # góp vốn hiện ra như khoản bị loại
    login(page, 'owner-MCH-018'); page.wait_for_selector('#pass .card')
    if page.locator('#revoke').count(): page.click('#revoke')

def test_isolation_in_ui(page):
    login(page, 'owner-MCH-018'); page.wait_for_selector('#case .card')
    st = page.evaluate("fetch('/api/cases/ORD-00373',{headers:{'X-User-Id':'owner-MCH-018'}}).then(r=>r.status)")
    assert st == 403

def test_flow_ledger_cell_opens_exact_transactions_and_receipt(page):
    login(page, 'owner-MCH-018'); page.wait_for_selector('#mx tbody tr')
    assert 'khớp tổng' in page.inner_text('#flow-check') and 'undefined' not in page.inner_text('#merchant')
    page.click('#mx tbody tr:has-text("COD") td.pos button')
    ids = page.locator('#lg tbody tr b:not(.num)').all_inner_texts(); assert sorted(ids) == ['ORD-00047', 'ORD-00710']
    page.click('[data-lg="|claim"]'); page.fill('#lg-q', 'zalopay'); assert page.locator('#lg tbody tr').count() == 1
    page.click('#ask-open'); page.fill('#ask-q', 'Khi nào tiền về?'); page.click('#ask-form button[type=submit]')
    page.wait_for_selector('#ask-receipt'); assert 'Không có dữ liệu nào rời hệ thống' in page.inner_text('#ask-receipt')
    page.set_viewport_size({'width': 390, 'height': 844}); assert page.evaluate('document.documentElement.scrollWidth') <= 390
    assert not page.errs
