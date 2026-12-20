import os, sys, tempfile, pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault('TRUENET_DB', os.path.join(tempfile.mkdtemp(), 'test.db'))
os.environ['TRUENET_LLM'] = 'off'
os.environ['TRUENET_DOTENV'] = 'off'

@pytest.fixture(scope='session')
def client():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c: yield c

def H(uid): return {'X-User-Id': uid}
