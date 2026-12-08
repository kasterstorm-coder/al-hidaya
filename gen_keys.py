from py_vapid import Vapid01 as Vapid
import base64
from cryptography.hazmat.primitives import serialization

v = Vapid()
v.generate_keys()

private_pem = v.private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.TraditionalOpenSSL,
    encryption_algorithm=serialization.NoEncryption()
).decode()

public_b64 = base64.urlsafe_b64encode(
    v.public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint
    )
).decode().rstrip('=')

print("PRIVATE_KEY =", repr(private_pem))
print("PUBLIC_KEY =", repr(public_b64))