"""Nhiều nhà cung cấp LLM: chọn Claude/Gemini theo key + TRUENET_LLM_PROVIDER, dự phòng khi bên chính lỗi, provider ghi đúng."""
import importlib, pytest
from app import agent, service, config

GOOD = {'root_cause': 'COD_NOT_REMITTED', 'headline': 'Thiếu 418.460đ', 'explanation': 'Hãng đã thu 436.000đ (PAY-000045, SHP-000003).', 'evidence_ids': ['PAY-000045']}

@pytest.fixture(autouse=True)
def _seeded(client): """Chạy riêng file này vẫn có dữ liệu pipeline."""

def _cfg(monkeypatch, **env):
    for k in ('ANTHROPIC_API_KEY', 'GEMINI_API_KEY', 'GOOGLE_API_KEY', 'TRUENET_LLM_PROVIDER', 'TRUENET_LLM'):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items(): monkeypatch.setenv(k, v)
    return importlib.reload(config)

@pytest.fixture(autouse=True)
def _restore_config():
    yield
    importlib.reload(config)

@pytest.mark.parametrize('env, expected', [
    ({}, []),
    ({'ANTHROPIC_API_KEY': 'a'}, ['claude']),
    ({'GEMINI_API_KEY': 'g'}, ['gemini']),
    ({'GOOGLE_API_KEY': 'g'}, ['gemini']),
    ({'ANTHROPIC_API_KEY': 'a', 'GEMINI_API_KEY': 'g'}, ['claude', 'gemini']),
    ({'ANTHROPIC_API_KEY': 'a', 'GEMINI_API_KEY': 'g', 'TRUENET_LLM_PROVIDER': 'gemini'}, ['gemini', 'claude']),
    ({'GEMINI_API_KEY': 'g', 'TRUENET_LLM_PROVIDER': 'claude'}, ['gemini']),      # muốn Claude nhưng không có key
    ({'ANTHROPIC_API_KEY': 'a', 'GEMINI_API_KEY': 'g', 'TRUENET_LLM': 'off'}, []),
])
def test_provider_selection(monkeypatch, env, expected):
    cfg = _cfg(monkeypatch, **env)
    assert cfg.LLM_PROVIDERS == expected and cfg.LLM_ENABLED == bool(expected)
    if expected: assert cfg.LLM_MODEL == cfg.MODELS[expected[0]]

def test_gemini_answer_goes_through_verifier(monkeypatch):
    c = service.case('ORD-00047')
    monkeypatch.setattr(agent, 'LLM_ENABLED', True); monkeypatch.setattr(agent, 'LLM_PROVIDERS', ['gemini'])
    monkeypatch.setattr(agent, 'LLM_PROVIDER', 'gemini')
    monkeypatch.setitem(agent.CALLERS, 'gemini', lambda p, s=None: GOOD)
    r = agent.run(c, 'explain')
    assert r['status'] == 'verified' and r['provider'] == 'gemini'
    monkeypatch.setitem(agent.CALLERS, 'gemini', lambda p, s=None: dict(GOOD, root_cause='NONE'))
    r = agent.run(c, 'explain')
    assert r['status'] == 'blocked' and r['provider'] == 'gemini' and r['shown']['root_cause'] == 'COD_NOT_REMITTED'

def test_fallback_to_second_provider(monkeypatch):
    c = service.case('ORD-00047')
    def boom(p, s=None): raise RuntimeError('quota')
    monkeypatch.setattr(agent, 'LLM_ENABLED', True); monkeypatch.setattr(agent, 'LLM_PROVIDERS', ['claude', 'gemini'])
    monkeypatch.setitem(agent.CALLERS, 'claude', boom)
    monkeypatch.setitem(agent.CALLERS, 'gemini', lambda p, s=None: GOOD)
    r = agent.run(c, 'explain')
    assert r['status'] == 'verified' and r['provider'] == 'gemini'
    monkeypatch.setitem(agent.CALLERS, 'gemini', boom)
    r = agent.run(c, 'explain')
    assert r['status'] == 'llm_unavailable' and 'quota' in r['error'] and r['shown']['root_cause'] == 'COD_NOT_REMITTED'

def test_second_opinion_uses_gemini(monkeypatch):
    c = service.case('ORD-00047')
    monkeypatch.setattr(agent, 'LLM_ENABLED', True); monkeypatch.setattr(agent, 'LLM_PROVIDERS', ['gemini'])
    seen = {}
    def gem(p, s=None): seen['system'] = s; return dict(root_cause=c['code'], reason='Hãng chưa chuyển tiền thu hộ.', evidence_ids=[], confidence=0.8)
    monkeypatch.setitem(agent.CALLERS, 'gemini', gem)
    r = agent.second_opinion(c, service.codes())
    assert r['provider'] == 'gemini' and r['status'] == 'agree' and seen['system'] == agent.SECOND_OPINION_PROMPT

def test_call_gemini_builds_request(monkeypatch):
    """Không gọi mạng: thay genai.Client bằng bản giả và kiểm tra tham số gửi đi."""
    genai = pytest.importorskip('google.genai')
    sent = {}
    class FakeModels:
        def generate_content(self, **kw):
            sent.update(kw)
            return type('R', (), {'text': '```json\n{"root_cause": "NONE"}\n```'})()
    class FakeClient:
        def __init__(self, **kw): sent['client'] = kw; self.models = FakeModels()
    monkeypatch.setattr(genai, 'Client', FakeClient)
    monkeypatch.setattr(agent, 'GEMINI_API_KEY', 'test-key')
    assert agent.call_gemini('xin chào') == {'root_cause': 'NONE'}
    cfg = sent['config']
    assert sent['client'] == {'api_key': 'test-key'} and sent['model'] == agent.GEMINI_MODEL and sent['contents'] == 'xin chào'
    assert cfg.system_instruction == agent.SYSTEM_PROMPT and cfg.temperature == 0 and cfg.response_mime_type == 'application/json'


def test_transient_error_retried_once_but_quota_is_not(monkeypatch):
    monkeypatch.setattr(agent.time, 'sleep', lambda s: None); n = {'k': 0}
    def fail(msg, ok_at):
        n['k'] = 0
        def f(prompt, system=None):
            n['k'] += 1
            if n['k'] < ok_at: raise RuntimeError(msg)
            return {'ok': True}
        return f
    monkeypatch.setitem(agent.CALLERS, 'gemini', fail('503 UNAVAILABLE', 2)); assert agent.call_llm('x', providers=['gemini']) == ('gemini', {'ok': True}) and n['k'] == 2
    monkeypatch.setitem(agent.CALLERS, 'gemini', fail('503 UNAVAILABLE', 9))
    with pytest.raises(RuntimeError): agent.call_llm('x', providers=['gemini'])
    assert n['k'] == 2
    monkeypatch.setitem(agent.CALLERS, 'gemini', fail('429 RESOURCE_EXHAUSTED', 9))
    with pytest.raises(RuntimeError): agent.call_llm('x', providers=['gemini'])
    assert n['k'] == 1
