"""Che dữ liệu cá nhân người mua trước khi vào API, prompt, log (Luật BVDLCN 2025 / NĐ 13/2023)."""
import re
def mask_name(name):
    if not isinstance(name, str) or not name.strip(): return name
    return ' '.join(w[0] + '***' for w in name.split())
PHONE = re.compile(r"\b0\d{2}\d{3,4}\d{3,4}\b")
ACCT = re.compile(r"\b\d{9,}\b")
def scrub_text(s):
    if not isinstance(s, str): return s
    return ACCT.sub('[đã che]', PHONE.sub('[đã che]', s))
