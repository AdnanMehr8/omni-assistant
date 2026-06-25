"""Crypto primitive catalog (cryptopp.md + openssl.md ground truth).

~40 entries across symmetric / asymmetric / hash / MAC / KDF / AEAD / signature
/ post-quantum. Used by `omni crypto primitives --recommend '<task>'` and by
the OpenClaw MCP server's `omni_crypto_primitives_recommend` tool.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Primitive:
    name: str
    category: str       # symmetric, asymmetric, hash, mac, kdf, aead, signature, pqc
    variants: list[str]
    notes: str

    def to_dict(self) -> dict:
        return {"name": self.name, "category": self.category,
                "variants": self.variants, "notes": self.notes}


CATALOG: list[Primitive] = [
    # --- Symmetric AEAD ---
    Primitive("AES-GCM", "aead", ["AES-128/192/256-GCM"],
              "hardware-accelerated (AES-NI); default TLS AEAD."),
    Primitive("ChaCha20-Poly1305", "aead", ["IETF variant"],
              "fast in software; preferred on mobile / no AES-NI."),
    Primitive("AES-CCM", "aead", ["AES-128/256-CCM"],
              "NIST AEAD; used in 802.15.4 / Bluetooth LE."),
    Primitive("AES-SIV", "aead", ["AES-128/256-SIV"],
              "nonce-misuse resistant AEAD."),

    # --- Symmetric block/stream ---
    Primitive("AES", "symmetric", ["128/192/256"],
              "default block cipher; modes: CBC/CTR/GCM/XTS."),
    Primitive("ChaCha20", "symmetric", ["8/12/20 rounds"],
              "stream cipher; IETF variant is 20 rounds."),
    Primitive("Camellia", "symmetric", ["128/192/256"],
              "NTT-designed; ISO/IEC 18033-3."),

    # --- Hashes ---
    Primitive("SHA-256", "hash", ["SHA-256/224"],
              "default hash; hardware-accelerated."),
    Primitive("SHA-3", "hash", ["SHA3-224/256/384/512", "SHAKE128/256"],
              "Keccak-based; SHAKE = XOF."),
    Primitive("BLAKE2", "hash", ["BLAKE2b/2s"],
              "faster than SHA-256 in software."),
    Primitive("SM3", "hash", ["SM3"],
              "Chinese standard hash (GM/T 0004)."),

    # --- MACs ---
    Primitive("HMAC", "mac", ["HMAC-SHA256/384/512"],
              "the standard MAC over a hash."),
    Primitive("Poly1305", "mac", ["Poly1305"],
              "one-time MAC; used with ChaCha20."),
    Primitive("BLAKE2-MAC", "mac", ["Keyed BLAKE2"],
              "PRF mode of BLAKE2; used in Wireguard."),

    # --- KDFs ---
    Primitive("HKDF", "kdf", ["HKDF-SHA256/384/512"],
              "RFC 5869; expand-then-extract for high-entropy IKM."),
    Primitive("PBKDF2", "kdf", ["PBKDF2-HMAC-SHA256"],
              "PKCS#5; legacy — for new systems prefer Argon2/scrypt."),
    Primitive("scrypt", "kdf", ["scrypt-N-r-p"],
              "RFC 7914; memory-hard password KDF."),
    Primitive("Argon2", "kdf", ["Argon2d/Argon2i/Argon2id"],
              "modern memory-hard KDF; recommended for new systems."),

    # --- Asymmetric ---
    Primitive("RSA", "asymmetric", ["2048/3072/4096"],
              "signing + encryption; avoid for new protocols if ECDSA/EdDSA viable."),
    Primitive("ECDH", "asymmetric", ["P-256/P-384/secp256k1"],
              "key agreement."),
    Primitive("ECDSA", "signature", ["P-256/P-384/secp256k1"],
              "Bitcoin/Ethereum signature scheme."),
    Primitive("Ed25519", "signature", ["Ed25519"],
              "fast, deterministic; default in SSH, Signal, etc."),
    Primitive("X25519", "asymmetric", ["X25519"],
              "ECDH; preferred over P-256 ECDH for new code."),

    # --- Post-quantum ---
    Primitive("ML-KEM", "pqc", ["ML-KEM-512/768/1024"],
              "formerly Kyber; FIPS 203 (2024)."),
    Primitive("ML-DSA", "pqc", ["ML-DSA-44/65/87"],
              "formerly Dilithium; FIPS 204 (2024)."),
    Primitive("SLH-DSA", "pqc", ["SLH-DSA-SHA2-128s/etc."],
              "formerly SPHINCS+; hash-based, conservative; FIPS 205 (2024)."),
    Primitive("Falcon", "pqc", ["Falcon-512/1024"],
              "NTRU-lattice; smaller signatures than ML-DSA; not yet FIPS."),

    # --- Protocols (TLS / QUIC) ---
    Primitive("TLS 1.3", "protocol", ["RFC 8446"],
              "mandates AEAD + (EC)DHE/ML-KEM key exchange."),
    Primitive("QUIC", "protocol", ["RFC 9000"],
              "UDP-based, multiplexed; uses TLS 1.3."),
    Primitive("HPKE", "protocol", ["RFC 9180"],
              "hybrid public-key encryption; built on AEAD + KEM + KDF."),
]


def lookup(name: str) -> Primitive | None:
    n = name.lower()
    for p in CATALOG:
        if p.name.lower() == n or any(n == v.lower() for v in p.variants):
            return p
    return None


def list_by_category(category: str) -> list[Primitive]:
    c = category.lower()
    return [p for p in CATALOG if p.category == c]


def recommend(task: str) -> list[Primitive]:
    """Naive keyword-based recommender. Good enough as a CLI + MCP tool."""
    t = task.lower()
    if "post-quantum" in t or "quantum" in t or "pqc" in t:
        return list_by_category("pqc")
    if "password" in t or "login" in t or "user" in t:
        return [p for p in CATALOG if p.name in {"Argon2", "scrypt", "PBKDF2"}]
    if "fast" in t and ("encrypt" in t or "aead" in t):
        return [p for p in CATALOG if p.name in {"ChaCha20-Poly1305", "AES-GCM", "AES-SIV"}]
    if "sign" in t or "signature" in t or "ed25519" in t:
        return [p for p in CATALOG if p.category == "signature"]
    if "kdf" in t or "key derivation" in t:
        return list_by_category("kdf")
    if "hash" in t or "digest" in t:
        return [p for p in CATALOG if p.category == "hash"]
    if "encrypt" in t or "symmetric" in t:
        return [p for p in CATALOG if p.category in {"symmetric", "aead"}]
    if "key agreement" in t or "ecdh" in t:
        return [p for p in CATALOG if p.name in {"ECDH", "X25519"}]
    return CATALOG[:5]
