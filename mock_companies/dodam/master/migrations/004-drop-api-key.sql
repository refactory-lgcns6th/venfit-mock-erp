-- 연동 인증을 Keycloak 토큰으로 전환해 사용하지 않는 API 인증키 열을 지운다.
ALTER TABLE employee DROP COLUMN api_key_hash;
ALTER TABLE employee DROP COLUMN api_key_version;
