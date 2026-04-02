from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta

import jwt

TEST_ADMIN_KID = "test-admin-1"

TEST_ADMIN_PRIVATE_KEY = """-----BEGIN PRIVATE KEY-----
MIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQCR5dT/BaYgPmYx
9o/PH6fYasjp3Hhfnk5ziyJiwF+CI5Smh8ytSVEdRAkuJg1henFgpiOib6qwj6lv
rcR7fQbuylQWJoxJWBTOk5KxkrOrEbKIg0gTvMf1uyvVKNS9QDUqdefDbk/BMfmu
sXQDJBkFngzm9dTvJTXGVYlVtbzfyHbzCWQUPfoiqekOCDxM2msbcGMNKKn7xcHS
JYMrkC1dj8X2lAKNMDU8h8xDUxZtZ36pjSMk5kRfd2NF0LywTRPaA/UWzmhhwPWv
03LVVFFW5e+qztTDIllAsXwB+2aViJQJ26qgjlEUL855dCXan1aZrMu/ojyZqhwS
x3T8WugLAgMBAAECggEAHKOJXm/87qphBCC6lPVJTMWVX7ab2GUqUCr5GnpZpSGX
3eKdTkysg/qldK4ahU50L/0c1Jdn4ZWptFbfUUA3GquTuu9hLUqBdxVnv7yk0Qk9
yuc+QEWX2MgfcA2+SNHwPb/8ORQPysQlF2IU/ELbOIuQS8vouvLKbf6/YRg2FZUn
sxL+cr+KtA3cym0GC0VGdUMVlgJE1a4gbDx+6ckohsAGGYU2JV817/GUyfubDH0d
pAd2Q9A1Ppo2t2EemAdUJdV5sIXU54NP3wqPuFPjeOYCQuEeMLvhfWGBk3pxdACC
1Y9CzHpd0K4vha8LxJkPhKczzRBKxq/GAq15qu3jbQKBgQDKnnIjxMlNKkJJ9kHR
W5aUJevsn1PG6jc9CHgSluLghU+ZxDi07FQ4x2BULTSEAA1QZRDyUvPZ1S/jmGvF
/6xQ4f54jvNHmBoSlOe4RWMOJOhVnOFj8T7yniRMhs9KEh5V8UDmj9oRR7GUPUBW
q/v9AIIJEe0IuFY/HIj8aWc/3wKBgQC4VdnBcd9edslfOppwoL6Ohff7yQFL3I34
K0wWXBnB5ZAF9WCxWB5lNOrhNyKZ3iaMXtSPPSMoziDTxY5Q17uDZVum24EIlTEi
AEvb77KfQ/2E3QlJ+oMclTgBbG0dfVEDUiSI1DcxiirS3l+y+LF/Ez9Y/uqvtOaF
Kk/bQjetVQKBgQCdsAoshC4V+9lzLk+y25Co44pksOrGV+l9emXYMc2H5rg4d1ma
lIJHXgM9/6BrSo8SDlXOAXj+AsguXKUjhwNYP0mIEdiL03gXFgPwiS+6Bkc6uck/
urS+pQyi8hfJEajCQeu8hB+2axFsyO6VhWurTwXkgSr0KmIU4+RIbM+KCQKBgQCq
2Tc4ahiDb0l479IQrYuwgU60mTqQW11iNI8S8k4VPnXcb+8sr+WMHB3Om9GAFzxX
QdV05U9fFJ2saiBboXf0cs8dubjAgbbGMswcju9ZWiTxLgTcAknfBhagiyQe/vVF
RK8D+t0lF1BVnTHJqWKpyucdzzcpn1tA9VSKfbco+QKBgHMfMoCKK/e7QR0eZFOB
cwX+W2kZwG3dEzEUuGeSKu+NybvX+804ncXcowkYSkLnuqSTEB6AU1XpgNkqfTdL
kP3a+iGh6oS64x/vnnPm3aX/AqlxKLDVct8DxuMMDr3sTj5bb/wzfE6IaPfzMz4x
EY6HuGm2M5jqUSvGBREiGMfc
-----END PRIVATE KEY-----
"""

TEST_ADMIN_PUBLIC_KEY = """-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAkeXU/wWmID5mMfaPzx+n
2GrI6dx4X55Oc4siYsBfgiOUpofMrUlRHUQJLiYNYXpxYKYjom+qsI+pb63Ee30G
7spUFiaMSVgUzpOSsZKzqxGyiINIE7zH9bsr1SjUvUA1KnXnw25PwTH5rrF0AyQZ
BZ4M5vXU7yU1xlWJVbW838h28wlkFD36IqnpDgg8TNprG3BjDSip+8XB0iWDK5At
XY/F9pQCjTA1PIfMQ1MWbWd+qY0jJOZEX3djRdC8sE0T2gP1Fs5oYcD1r9Ny1VRR
VuXvqs7UwyJZQLF8AftmlYiUCduqoI5RFC/OeXQl2p9WmazLv6I8maocEsd0/Fro
CwIDAQAB
-----END PUBLIC KEY-----
"""


def admin_public_key_b64() -> str:
    return base64.b64encode(TEST_ADMIN_PUBLIC_KEY.encode("utf-8")).decode("utf-8")


def make_admin_jwt(subject: str = "test-admin") -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
    }
    return jwt.encode(
        payload,
        TEST_ADMIN_PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": TEST_ADMIN_KID},
    )


def make_api_jwt(
    *,
    user_id: int = 1,
    tenant_id: str = "tenant-test",
    subject: str = "test-user",
    email: str = "intern@dna.example.com",
    full_name: str = "Intern User",
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "user_id": user_id,
        "tenant_id": tenant_id,
        "email": email,
        "full_name": full_name,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
    }
    return jwt.encode(
        payload,
        TEST_ADMIN_PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": TEST_ADMIN_KID},
    )
