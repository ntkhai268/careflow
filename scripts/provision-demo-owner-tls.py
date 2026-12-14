"""Provision private local-demo mTLS identities for patient ownership checks."""
import datetime as dt
import ipaddress
import json
import os
from pathlib import Path
import secrets
import subprocess

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / "local-dev" / "secrets"
TARGET = SECRETS / "owner-mtls"
ENV_FILE = ROOT / "local-dev" / "docker" / "owner-mtls.env"
CALLERS = ("appointment-service", "queue-service", "notification-service", "consultation-service")

if TARGET.exists() or ENV_FILE.exists():
    raise SystemExit("Owner mTLS material already exists or is incomplete; preserve it and inspect manually.")
callers = json.loads((SECRETS / "callers.json").read_text(encoding="utf-8"))
readers = {name: callers[name]["secret"] for name in CALLERS}
if any(len(value) < 32 for value in readers.values()):
    raise SystemExit("Missing local caller credentials.")

TARGET.mkdir(parents=True)
password = secrets.token_urlsafe(32)
now = dt.datetime.now(dt.timezone.utc)
ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "CareFlow local demo owner CA")])
ca = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name)
      .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
      .not_valid_before(now - dt.timedelta(minutes=5)).not_valid_after(now + dt.timedelta(days=365))
      .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
      .sign(ca_key, hashes.SHA256()))
(TARGET / "ca.crt").write_bytes(ca.public_bytes(serialization.Encoding.PEM))

def create_identity(name, server=False):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    builder = (x509.CertificateBuilder().subject_name(subject).issuer_name(ca_name)
               .public_key(key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(now - dt.timedelta(minutes=5)).not_valid_after(now + dt.timedelta(days=365))
               .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
               .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH if server else ExtendedKeyUsageOID.CLIENT_AUTH]), critical=False))
    if server:
        builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
    cert = builder.sign(ca_key, hashes.SHA256())
    data = pkcs12.serialize_key_and_certificates(name.encode(), key, cert, [ca], serialization.BestAvailableEncryption(password.encode()))
    (TARGET / f"{name}.p12").write_bytes(data)

create_identity("patient-owner", server=True)
for caller in CALLERS:
    create_identity(caller)
environment = dict(os.environ, CAREFLOW_DEMO_MTLS_PASSWORD=password)
subprocess.run(["keytool", "-importcert", "-noprompt", "-alias", "careflow-demo-owner-ca", "-file", str(TARGET / "ca.crt"),
                "-keystore", str(TARGET / "truststore.p12"), "-storetype", "PKCS12", "-storepass:env", "CAREFLOW_DEMO_MTLS_PASSWORD"],
               check=True, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ENV_FILE.write_text("CAREFLOW_DEMO_MTLS_PASSWORD=" + password + "\nPATIENT_OWNER_READERS_JSON=" + json.dumps(readers, separators=(",", ":")) + "\n", encoding="utf-8")
print("Private local owner mTLS material created.")
