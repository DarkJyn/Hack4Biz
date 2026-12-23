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

def nav(page, view):
    page.click(f'#side [data-nav="{view}"]'); page.wait_for_selector(f'#{view}', state='visible')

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
    login(page, 'owner-MCH-018'); nav(page, 'pass-band'); page.wait_for_selector('#pass .card')
    if page.locator('#give').count(): page.click('#give'); page.wait_for_selector('#consent-state')
    login(page, 'rm-01'); page.wait_for_selector('#pf tbody tr'); page.click('tr[data-m="MCH-018"]'); page.wait_for_selector('#b-detail #verified')
    assert '80.000.000đ' in page.inner_text('#b-detail')       # góp vốn hiện ra như khoản bị loại
    login(page, 'owner-MCH-018'); nav(page, 'pass-band'); page.wait_for_selector('#pass .card')
    if page.locator('#revoke').count(): page.click('#revoke')

def test_isolation_in_ui(page):
    login(page, 'owner-MCH-018'); page.click('[data-demo="ORD-00047"]'); page.wait_for_selector('#case .card')
    st = page.evaluate("fetch('/api/cases/ORD-00373',{headers:{'X-User-Id':'owner-MCH-018'}}).then(r=>r.status)")
    assert st == 403
    login(page, 'owner-MCH-011'); page.wait_for_selector('#map svg')      # đổi người: không còn dấu vết cửa hàng cũ trong DOM
    assert 'ORD-00047' not in page.content() and 'Organic' not in page.inner_text('#shell')
    page.goto(URL + '/#/don/ORD-00047'); page.wait_for_selector('.toast'); assert '418.460' not in page.content()

def test_flow_ledger_cell_opens_exact_transactions_and_receipt(page):
    login(page, 'owner-MCH-018'); nav(page, 'flow-band'); page.wait_for_selector('#mx tbody tr')
    assert 'khớp tổng' in page.inner_text('#flow-check') and 'undefined' not in page.inner_text('#merchant')
    page.click('#mx tbody tr:has-text("COD") td.pos button')
    ids = page.locator('#lg tbody tr b:not(.num)').all_inner_texts(); assert sorted(ids) == ['ORD-00047', 'ORD-00710']
    page.click('#mx tfoot [data-lg="|claim"]'); page.fill('#lg-q', 'zalopay'); assert page.locator('#lg tbody tr').count() == 1
    page.click('#ask-open'); page.fill('#ask-q', 'Khi nào tiền về?'); page.click('#ask-form button[type=submit]')
    page.wait_for_selector('#ask-receipt'); assert 'Không có dữ liệu nào rời hệ thống' in page.inner_text('#ask-receipt')
    page.set_viewport_size({'width': 390, 'height': 844}); assert page.evaluate('document.documentElement.scrollWidth') <= 390
    assert not page.errs

def test_river_matches_engine_and_drills_down(page):
    login(page, 'owner-MCH-011'); page.wait_for_selector('#map svg')
    for amt in ('1.838.585đ', '3.614.346đ', '1.854.000đ', '3.304.897đ'): assert amt in page.inner_text('#map')
    page.click('#map .rr.wait'); page.wait_for_selector('#flow-band', state='visible')
    assert page.locator('#lg tbody tr').count() == 5 and page.locator('#lg .pill.wait').count() == 5
    page.go_back(); page.wait_for_selector('#ov', state='visible')
    assert not page.errs

def test_every_view_on_phone_has_no_overflow_or_undefined(page):
    login(page, 'owner-MCH-018'); page.wait_for_selector('#map svg'); page.set_viewport_size({'width': 390, 'height': 844}); page.wait_for_timeout(200)
    for h, v in (('tong-quan', 'ov'), ('viec', 'queue-band'), ('dong-tien', 'flow-band'), ('lich', 'cal-band'), ('phi', 'fee-band'), ('kenh', 'rails-band'), ('ho-chieu', 'pass-band'), ('ket-noi', 'link-band'), ('hoi', 'ask-band'), ('don/ORD-00047', 'case-band')):
        page.evaluate("h => { location.hash = '#/' + h }", h); page.wait_for_selector(f'#{v}', state='visible'); page.wait_for_timeout(150)
        assert page.evaluate('document.documentElement.scrollWidth') <= 390, v
        t = page.inner_text(f'#{v}'); assert 'undefined' not in t and 'NaN' not in t and '[object' not in t, v
    assert not page.errs

def test_answers_are_structured_and_question_is_escaped(page):
    login(page, 'owner-MCH-018'); page.click('#ask-open')
    def ask(q): page.fill('#ask-q', q); page.click('#ask-form button[type=submit]'); page.wait_for_selector('#ask-now #ask-status')
    ask('Khi nào tiền về?'); assert page.locator('#ask-now .dlr').count() == 3
    ask('Tôi đang thiếu bao nhiêu, đòi ai?'); assert page.locator('#ask-now .task').count() >= 3 and '1.567.890đ' in page.inner_text('#ask-now .split')
    ask('<img src=x onerror="window.__xss=1"> hoàn tiền giùm tôi'); page.wait_for_timeout(200)
    assert page.evaluate('window.__xss') is None and page.locator('#ask-out img').count() == 0 and page.locator('#ask-now .stopb').count() == 1
    assert page.locator('#ask-receipt').count() == 1 and page.locator('.turn').count() == 3
    page.click('#ask-now .task >> nth=0'); page.wait_for_selector('#case .jour'); assert not page.errs

def test_connect_scan_files_and_embed(page):
    login(page, 'owner-MCH-018'); nav(page, 'link-band'); page.wait_for_selector('#drop'); assert '59 đơn' in page.inner_text('#pipe')
    page.click('#cx-sample'); page.wait_for_selector('.scan'); t = page.inner_text('.scan')
    assert '1.851.576đ' in t and '1.511.869đ' in t and 'Đã bỏ: Tên khách, Số điện thoại' in t and '1.853.890đ' in t
    page.set_input_files('#cx-file', [dict(name='<img src=x onerror=window.__x=1>.csv', mimeType='text/csv', buffer='Mã đơn,Ngày bán,Hình thức thanh toán,Tổng tiền\n<img src=x onerror=window.__x=1>,01/09/2026,MoMo,100000\n'.encode())])
    page.wait_for_selector('.scan h2:has-text("1 đơn")'); assert page.evaluate('window.__x') is None and page.locator('.scan img').count() == 0
    page.set_input_files('#cx-file', [dict(name='a.csv', mimeType='text/csv', buffer=b'a,b\n1,2\n')]); page.wait_for_selector('#cx-err:not(:empty)')
    page.click('[data-way="grant"]'); assert 'Chưa nối thật' in page.inner_text('#way')
    page.click('[data-way="embed"]'); page.click('#cx-on'); f = page.frame_locator('.phone iframe'); f.locator('#w-short').wait_for(); assert f.locator('#w-short').inner_text() == '1.853.890đ'
    page.click('#cx-off'); f.locator('#w-off').wait_for(); page.set_viewport_size({'width': 390, 'height': 844}); assert page.evaluate('document.documentElement.scrollWidth') <= 390
    assert not page.errs
