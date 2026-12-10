#!/usr/bin/env python3
"""update.json 서명 확인 (뮤즈검수 M-032·M-040, v0.30.10부터)

PC 앱 v0.30.10 이상은 update.json의 "sig"가 아래 공개키로 확인될 때만 업데이트를 받는다.
sig가 빠지거나 틀리면 업데이트가 조용히 멈추므로, update.json을 바꿀 때마다 이 스크립트로 확인한다.

  python3 tools/check_update_sig.py update.json                       # update.json 확인
  python3 tools/check_update_sig.py --raw 0.30.10 <sha256> <sig>      # 릴리스 전에 값만 확인

서명 내용: "hitdeck-update|버전|sha256" · ECDSA P-256 + SHA-256 · IEEE P1363(r||s) base64
공개키는 hitdeck 저장소 src/HitDeck/Services/UpdateService.cs 의 UpdatePublicKey와 같아야 한다.
"""
import base64, json, re, sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

PUBLIC_KEY = "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEaKemdPTJ3qm+xRNDihhzTXJ4cYqW4GkpHR7CtLsJrUGk80DAokNK9rJ2vDv8NAuG6eQlp8W4xXgwnJOSNurqDg=="


def verify(ver: str, sha: str, sig: str) -> bool:
    try:
        key = serialization.load_der_public_key(base64.b64decode(PUBLIC_KEY))
        raw = base64.b64decode(sig, validate=True)
        if len(raw) != 64:
            return False
        der = encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big"))
        key.verify(der, f"hitdeck-update|{ver}|{sha}".encode(), ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, ValueError):
        return False


def main(argv):
    if len(argv) == 5 and argv[1] == "--raw":
        ver, sha, sig = argv[2], argv[3].strip().lower(), argv[4].strip()
        ok = verify(ver, sha, sig)
        print(("서명 맞음" if ok else "서명 틀림") + f": v{ver}")
        return 0 if ok else 1
    path = argv[1] if len(argv) > 1 else "update.json"
    d = json.load(open(path, encoding="utf-8"))
    ver, sha, sig, url = d.get("version", ""), d.get("sha256", ""), d.get("sig", ""), d.get("url", "")
    errs = []
    if not re.fullmatch(r"\d+\.\d+\.\d+", ver):
        errs.append(f"version 형식이 이상해요: {ver!r}")
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        errs.append("sha256이 64자리 소문자 16진수가 아니에요")
    if f"/v{ver}/" not in url:
        errs.append(f"url에 /v{ver}/ 가 없어요: {url}")
    if not sig:
        errs.append('"sig"가 없어요 (v0.30.10 이상 PC는 업데이트를 못 받아요)')
    elif not verify(ver, sha, sig):
        errs.append('"sig"가 공개키로 확인되지 않아요 (버전·sha256·sig 중 하나가 틀림)')
    if errs:
        print(f"{path}: 문제 {len(errs)}개")
        for e in errs:
            print(" - " + e)
        return 1
    print(f"{path}: v{ver} 서명 맞음")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
