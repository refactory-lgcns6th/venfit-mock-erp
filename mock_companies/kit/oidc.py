"""Keycloak이 발급한 ERP용 access token 검증. 두 회사의 연동 gateway가 함께 쓴다.

401 = 토큰 문제, 403 = scope 문제, 502 = 공개키 목록을 받지 못함. 계정·권한 확인은 각 gateway가 이어서 한다.
"""
import os

import jwt

from kit.web import HttpError


class TokenVerifier:
    def __init__(self, audience: str, cooldown: float = 30):
        """cooldown: 모르는 kid 때문에 공개키 목록을 다시 받는 최소 간격(초). 테스트만 0을 쓴다."""
        self.audience = audience
        self.issuer = os.environ.get("ERP_TOKEN_ISSUER", "")
        url = os.environ.get("ERP_TOKEN_JWKS_URL") or self.issuer + "/protocol/openid-connect/certs"
        self.keys = jwt.PyJWKClient(url, timeout=5, cooldown_duration=cooldown) if self.issuer else None

    def __call__(self, req) -> tuple[str, str]:
        """(사번, 토큰). 조회가 아닌 요청은 erp.write scope도 본다."""
        scheme, _, token = (req.header("Authorization") or "").partition(" ")
        try:
            header = jwt.get_unverified_header(token)
            if scheme.lower() != "bearer" or header.get("alg") != "RS256" or not header.get("kid"):
                raise jwt.InvalidTokenError
            claims = jwt.decode(token, self._key(header["kid"]), algorithms=["RS256"], audience=self.audience,
                                issuer=self.issuer, leeway=30, options={"require": ["exp", "iss", "aud"]})
        except jwt.PyJWTError:
            raise HttpError(401, "유효한 ERP 토큰이 필요합니다.") from None
        emp = claims.get("empNo")
        if not isinstance(emp, str) or not emp.strip():
            raise HttpError(401, "토큰에 사번(empNo)이 없습니다.")
        scope = claims.get("scope")
        if req.method != "GET" and not (isinstance(scope, str) and "erp.write" in scope.split()):
            raise HttpError(403, "토큰에 erp.write scope가 없습니다.")
        return emp, token

    def _key(self, kid):
        if not self.keys:
            raise HttpError(502, "토큰 발급자(ERP_TOKEN_ISSUER)가 설정되지 않았습니다.")
        try:
            self.keys.get_jwk_set()
        except (jwt.PyJWTError, OSError, ValueError, TypeError):  # 뒤의 둘: 목록이 깨진 JSON이거나 키 값의 타입이 틀림
            raise HttpError(502, "토큰 공개키를 가져오지 못했습니다.") from None
        try:
            return self.keys.get_signing_key(kid)
        except (jwt.PyJWKClientConnectionError, jwt.PyJWKSetError, OSError, ValueError, TypeError):  # 새 kid로 다시 받다가 실패
            raise HttpError(502, "토큰 공개키를 가져오지 못했습니다.") from None
