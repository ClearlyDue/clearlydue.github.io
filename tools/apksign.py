"""Sign an Android APK with APK Signature Scheme v2 (Android 7.0+), without the Android SDK.

    python3 tools/apksign.py sign   <unsigned.apk> <out.apk> <keystore.p12/.jks (PKCS12)> <password-file> [alias]
    python3 tools/apksign.py verify <signed.apk>

The release build pipeline signs automatically once the repository secrets CD_KEYSTORE_B64 and
CD_KEYSTORE_PASSWORD exist; this tool covers the time before that. The CI job also checks the result with apksigner.
"""
import hashlib, struct, sys, zipfile
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import pkcs12

V2_ID = 0x7109871A
RSA_PKCS1_SHA256 = 0x0103
MAGIC = b'APK Sig Block 42'
CHUNK = 1 << 20


def lp(b):  # uint32 length prefix
    return struct.pack('<I', len(b)) + b


def find_eocd(data):
    for i in range(len(data) - 22, max(-1, len(data) - 22 - 65536), -1):
        if data[i:i + 4] == b'PK\x05\x06' and i + 22 + struct.unpack_from('<H', data, i + 20)[0] == len(data):
            return i
    raise ValueError('not a zip: no end of central directory')


def digest_v2(sections):
    chunks = []
    for sec in sections:
        for o in range(0, len(sec), CHUNK):
            c = sec[o:o + CHUNK]
            chunks.append(hashlib.sha256(b'\xa5' + struct.pack('<I', len(c)) + c).digest())
    return hashlib.sha256(b'\x5a' + struct.pack('<I', len(chunks)) + b''.join(chunks)).digest()


def check_alignment(data):
    z = zipfile.ZipFile(__import__('io').BytesIO(data))
    bad = []
    for i in z.infolist():
        if i.compress_type == zipfile.ZIP_STORED:
            n, e = struct.unpack_from('<HH', data, i.header_offset + 26)
            off = i.header_offset + 30 + n + e
            need = 4096 if i.filename.endswith('.so') else 4
            if off % need: bad.append((i.filename, off))
    return bad


def sign(src, dst, keystore, pwfile, alias=None):
    data = open(src, 'rb').read()
    if b'APK Sig Block 42' in data[-200000:]: raise SystemExit('input is already signed')
    bad = check_alignment(data)
    if bad: raise SystemExit('APK is not zip-aligned: %s' % bad[:3])
    pw = open(pwfile, 'rb').read().strip()
    key, cert, _ = pkcs12.load_key_and_certificates(open(keystore, 'rb').read(), pw)
    eocd = find_eocd(data)
    cd_off, = struct.unpack_from('<I', data, eocd + 16)
    digest = digest_v2([data[:cd_off], data[cd_off:eocd], data[eocd:]])
    cert_der = cert.public_bytes(serialization.Encoding.DER)
    signed_data = lp(lp(struct.pack('<I', RSA_PKCS1_SHA256) + lp(digest))) + lp(lp(cert_der)) + lp(b'')
    sig = key.sign(signed_data, padding.PKCS1v15(), hashes.SHA256())
    pub = key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    signer = lp(signed_data) + lp(lp(struct.pack('<I', RSA_PKCS1_SHA256) + lp(sig))) + lp(pub)
    value = lp(lp(signer))
    pair = struct.pack('<Q', 4 + len(value)) + struct.pack('<I', V2_ID) + value
    size = len(pair) + 8 + 16
    block = struct.pack('<Q', size) + pair + struct.pack('<Q', size) + MAGIC
    eocd_new = bytearray(data[eocd:])
    struct.pack_into('<I', eocd_new, 16, cd_off + len(block))
    open(dst, 'wb').write(data[:cd_off] + block + data[cd_off:eocd] + bytes(eocd_new))
    print('signed', dst, 'certificate SHA-256', cert.fingerprint(hashes.SHA256()).hex(':').upper())


def verify(path):
    data = open(path, 'rb').read()
    eocd = find_eocd(data)
    cd_off, = struct.unpack_from('<I', data, eocd + 16)
    if data[cd_off - 16:cd_off] != MAGIC: raise SystemExit('no APK Signing Block')
    size, = struct.unpack_from('<Q', data, cd_off - 24)
    start = cd_off - size - 8
    if struct.unpack_from('<Q', data, start)[0] != size: raise SystemExit('bad signing block size')
    p, end, v2 = start + 8, cd_off - 24, None
    while p < end:
        ln, = struct.unpack_from('<Q', data, p); id_, = struct.unpack_from('<I', data, p + 8)
        if id_ == V2_ID: v2 = data[p + 12:p + 8 + ln]
        p += 8 + ln
    if v2 is None: raise SystemExit('no v2 signature')

    def rd(b, o):
        n, = struct.unpack_from('<I', b, o); return b[o + 4:o + 4 + n], o + 4 + n
    signers, _ = rd(v2, 0); signer, _ = rd(signers, 0)
    signed_data, o = rd(signer, 0); sigs, o = rd(signer, o); pub, o = rd(signer, o)
    digests, o2 = rd(signed_data, 0); certs, _ = rd(signed_data, o2)
    d1, _ = rd(digests, 0); alg, = struct.unpack_from('<I', d1, 0); want, _ = rd(d1, 4)
    s1, _ = rd(sigs, 0); salg, = struct.unpack_from('<I', s1, 0); sig, _ = rd(s1, 4)
    c1, _ = rd(certs, 0); cert = x509.load_der_x509_certificate(c1)
    assert alg == salg == RSA_PKCS1_SHA256, 'unexpected algorithm'
    assert cert.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo) == pub, 'public key mismatch'
    cert.public_key().verify(sig, signed_data, padding.PKCS1v15(), hashes.SHA256())
    eocd_b = bytearray(data[eocd:]); struct.pack_into('<I', eocd_b, 16, start)
    got = digest_v2([data[:start], data[cd_off:eocd], bytes(eocd_b)])
    assert got == want, 'content digest mismatch'
    names = zipfile.ZipFile(path).namelist()
    assert 'AndroidManifest.xml' in names and 'classes.dex' in names, 'not an APK'
    print('verified v2 signature:', cert.subject.rfc4514_string(), 'SHA-256', cert.fingerprint(hashes.SHA256()).hex(':').upper())


if __name__ == '__main__':
    if len(sys.argv) >= 6 and sys.argv[1] == 'sign': sign(*sys.argv[2:7])
    elif len(sys.argv) == 3 and sys.argv[1] == 'verify': verify(sys.argv[2])
    else: print(__doc__); sys.exit(2)
