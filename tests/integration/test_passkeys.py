"""Passkeys (B8): a software authenticator walks the whole second step: register, then sign in with it."""
import base64
import hashlib
import json
import struct

import cbor2
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from app.core import deps
from app.core.settings import Settings
from tests.integration.test_auth_db import API, STAFF, api  # noqa: F401  (api is a fixture)

ORIGIN = "http://localhost:5173"
RP = "localhost"


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class Authenticator:
    """Just enough of a security key: makes a P-256 credential and signs challenges."""

    def __init__(self):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.credential_id = b"cred-" + hashlib.sha256(b"seed").digest()[:16]
        self.counter = 0

    def _auth_data(self, with_key: bool) -> bytes:
        flags = 0x01 | 0x04 | (0x40 if with_key else 0)  # user present, user verified, attested credential data
        out = hashlib.sha256(RP.encode()).digest() + bytes([flags]) + struct.pack(">I", self.counter)
        if with_key:
            numbers = self.key.public_key().public_numbers()
            cose = {1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, "big"), -3: numbers.y.to_bytes(32, "big")}
            out += b"\0" * 16 + struct.pack(">H", len(self.credential_id)) + self.credential_id + cbor2.dumps(cose)
        return out

    def _client(self, kind: str, challenge: str) -> bytes:
        return json.dumps({"type": kind, "challenge": challenge, "origin": ORIGIN, "crossOrigin": False}).encode()

    def register(self, options: dict) -> dict:
        client = self._client("webauthn.create", options["challenge"])
        attestation = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": self._auth_data(True)})
        return {"id": b64(self.credential_id), "rawId": b64(self.credential_id), "type": "public-key",
                "response": {"clientDataJSON": b64(client), "attestationObject": b64(attestation)}}

    def sign_in(self, options: dict) -> dict:
        self.counter += 1
        client = self._client("webauthn.get", options["challenge"])
        data = self._auth_data(False)
        signature = self.key.sign(data + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
        return {"id": b64(self.credential_id), "rawId": b64(self.credential_id), "type": "public-key",
                "response": {"clientDataJSON": b64(client), "authenticatorData": b64(data), "signature": b64(signature)}}


def sign_in_with_password(client, email="lead@example.invalid"):
    return client.post(f"{API}/auth/login", json={"email": email, "password": STAFF["password"]})


def test_the_password_alone_still_works_when_passkeys_are_off(api):  # noqa: F811
    client, _ = api
    assert "access_token" in sign_in_with_password(client).json()


def test_a_lead_can_reset_the_passkeys_of_a_person_who_lost_the_device(api):  # noqa: F811
    client, _ = api
    deps.get_config_service().set("auth.passkey_mode", "required", "test", "test")
    first = client.post(f"{API}/auth/login", json={"identifier": "cust@example.invalid", "password": STAFF["password"]}).json()
    begun = client.post(f"{API}/auth/passkey/options", json={"mfa_token": first["mfa_token"]}).json()
    assert client.post(f"{API}/auth/passkey/verify", json={"step_token": begun["step_token"],
                                                         "credential": Authenticator().register(begun["options"])}).status_code == 200
    again = client.post(f"{API}/auth/login", json={"identifier": "cust@example.invalid", "password": STAFF["password"]}).json()
    assert again["mfa_required"] and not again["enroll"]  # a passkey exists, and this laptop does not hold it

    deps.get_config_service().set("auth.passkey_mode", "off", "test", "test")
    lead = {"Authorization": "Bearer " + sign_in_with_password(client).json()["access_token"]}
    deps.get_config_service().set("auth.passkey_mode", "required", "test", "test")
    assert client.delete(f"{API}/admin/users/u-c/passkeys", headers=lead).status_code == 200
    after = client.post(f"{API}/auth/login", json={"identifier": "cust@example.invalid", "password": STAFF["password"]}).json()
    assert after["mfa_required"] and after["enroll"]  # asked to register a new one
    assert client.delete(f"{API}/admin/users/nobody/passkeys", headers=lead).status_code == 404


def test_a_dev_server_on_another_localhost_port_is_accepted_but_not_in_production():
    from app.modules.auth import passkeys

    dev = passkeys._relying_party(Settings(app_profile="dev"), "http://localhost:5199")[2]
    assert "http://localhost:5199" in dev
    assert "http://localhost:5199" not in passkeys._relying_party(Settings(app_profile="production"), "http://localhost:5199")[2]
    assert "http://evil.example" not in passkeys._relying_party(Settings(app_profile="dev"), "http://evil.example")[2]


def test_a_customer_gets_the_same_second_step_after_email_or_phone_and_password(api):  # noqa: F811
    client, _ = api
    deps.get_config_service().set("auth.passkey_mode", "required", "test", "test")
    key = Authenticator()
    for who in ("cust@example.invalid", "9000000001"):  # the email, then the linked phone number
        first = client.post(f"{API}/auth/login", json={"identifier": who, "password": STAFF["password"]}).json()
        assert first["mfa_required"] and "access_token" not in first
        begun = client.post(f"{API}/auth/passkey/options", json={"mfa_token": first["mfa_token"]}).json()
        credential = key.register(begun["options"]) if begun["kind"] == "register" else key.sign_in(begun["options"])
        done = client.post(f"{API}/auth/passkey/verify", json={"step_token": begun["step_token"], "credential": credential})
        assert done.status_code == 200 and done.json()["role"] == "customer"


def test_required_mode_registers_a_passkey_first_and_asks_for_it_every_time_after(api):  # noqa: F811
    client, _ = api
    deps.get_config_service().set("auth.passkey_mode", "required", "test", "test")
    key = Authenticator()

    first = sign_in_with_password(client).json()  # no passkey yet: register one
    assert first["mfa_required"] and first["enroll"] and "access_token" not in first
    begun = client.post(f"{API}/auth/passkey/options", json={"mfa_token": first["mfa_token"]}).json()
    assert begun["kind"] == "register"
    done = client.post(f"{API}/auth/passkey/verify", json={"step_token": begun["step_token"],
                                                          "credential": key.register(begun["options"])})
    assert done.status_code == 200 and done.json()["role"] == "lead" and "access_token" in done.json()
    replay = client.post(f"{API}/auth/passkey/verify", json={"step_token": begun["step_token"],
                                                            "credential": key.register(begun["options"])})
    assert replay.status_code == 401  # a step is spent once

    again = sign_in_with_password(client).json()  # now the passkey is asked for
    assert again["mfa_required"] and not again["enroll"]
    begun = client.post(f"{API}/auth/passkey/options", json={"mfa_token": again["mfa_token"]}).json()
    assert begun["kind"] == "authenticate"
    ok = client.post(f"{API}/auth/passkey/verify", json={"step_token": begun["step_token"],
                                                        "credential": key.sign_in(begun["options"])})
    assert ok.status_code == 200 and "access_token" in ok.json()

    other = Authenticator()  # another device's key cannot answer for this account
    third = sign_in_with_password(client).json()
    begun = client.post(f"{API}/auth/passkey/options", json={"mfa_token": third["mfa_token"]}).json()
    bad = client.post(f"{API}/auth/passkey/verify", json={"step_token": begun["step_token"],
                                                         "credential": other.sign_in(begun["options"])})
    assert bad.status_code == 401


def test_optional_mode_only_asks_users_who_registered_one_and_a_wrong_password_never_gets_a_step(api):  # noqa: F811
    client, _ = api
    deps.get_config_service().set("auth.passkey_mode", "optional", "test", "test")
    assert "access_token" in sign_in_with_password(client).json()  # none registered: straight in
    wrong = client.post(f"{API}/auth/login", json={"email": "lead@example.invalid", "password": "nope"})
    assert wrong.status_code == 401 and "mfa_token" not in wrong.text
    assert client.post(f"{API}/auth/passkey/options", json={"mfa_token": "garbage"}).status_code == 401
