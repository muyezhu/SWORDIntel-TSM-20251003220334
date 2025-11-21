import pytest
import os
from tsm_pqc_prototype import KyberKEM, DilithiumSign, QuantumResistantCrypto
from cryptography.exceptions import InvalidTag


class TestKyberKEM:
    def test_keygen_returns_correct_sizes(self):
        kyber = KyberKEM(security_level=3)
        pk, sk = kyber.keygen()
        assert len(pk) == 1184
        assert len(sk) == 2400

    def test_keygen_level1(self):
        kyber = KyberKEM(security_level=1)
        pk, sk = kyber.keygen()
        assert len(pk) == 800
        assert len(sk) == 800

    def test_keygen_level5(self):
        kyber = KyberKEM(security_level=5)
        pk, sk = kyber.keygen()
        assert len(pk) == 1568
        assert len(sk) == 3168

    def test_invalid_security_level(self):
        with pytest.raises(ValueError, match="Invalid security level"):
            KyberKEM(security_level=4)

    def test_encaps_returns_correct_sizes(self):
        kyber = KyberKEM(security_level=3)
        pk, _ = kyber.keygen()
        ct, ss = kyber.encaps(pk)
        assert len(ct) == 1088
        assert len(ss) == 32

    def test_encaps_invalid_pk_size(self):
        kyber = KyberKEM(security_level=3)
        with pytest.raises(ValueError, match="Invalid public key size"):
            kyber.encaps(os.urandom(100))

    def test_decaps_returns_correct_size(self):
        kyber = KyberKEM(security_level=3)
        pk, sk = kyber.keygen()
        ct, _ = kyber.encaps(pk)
        ss = kyber.decaps(ct, sk)
        assert len(ss) == 32

    def test_decaps_invalid_ciphertext_size(self):
        kyber = KyberKEM(security_level=3)
        _, sk = kyber.keygen()
        with pytest.raises(ValueError, match="Invalid ciphertext size"):
            kyber.decaps(os.urandom(100), sk)

    def test_decaps_invalid_sk_size(self):
        kyber = KyberKEM(security_level=3)
        pk, _ = kyber.keygen()
        ct, _ = kyber.encaps(pk)
        with pytest.raises(ValueError, match="Invalid secret key size"):
            kyber.decaps(ct, os.urandom(100))


class TestDilithiumSign:
    def test_keygen_returns_correct_sizes(self):
        dil = DilithiumSign(level=3)
        vk, sk = dil.keygen()
        assert len(vk) == 1952
        assert len(sk) == 4000

    def test_keygen_level2(self):
        dil = DilithiumSign(level=2)
        vk, sk = dil.keygen()
        assert len(vk) == 1312
        assert len(sk) == 2528

    def test_keygen_level5(self):
        dil = DilithiumSign(level=5)
        vk, sk = dil.keygen()
        assert len(vk) == 2592
        assert len(sk) == 4864

    def test_invalid_security_level(self):
        with pytest.raises(ValueError, match="Invalid security level"):
            DilithiumSign(level=4)

    def test_sign_returns_correct_size(self):
        dil = DilithiumSign(level=3)
        _, sk = dil.keygen()
        sig = dil.sign(b"test message", sk)
        assert len(sig) == 3293

    def test_sign_invalid_sk_size(self):
        dil = DilithiumSign(level=3)
        with pytest.raises(ValueError, match="Invalid signing key size"):
            dil.sign(b"test", os.urandom(100))

    def test_verify_returns_true(self):
        dil = DilithiumSign(level=3)
        vk, sk = dil.keygen()
        msg = b"test message"
        sig = dil.sign(msg, sk)
        assert dil.verify(msg, sig, vk) is True

    def test_verify_invalid_vk_size(self):
        dil = DilithiumSign(level=3)
        with pytest.raises(ValueError, match="Invalid verification key size"):
            dil.verify(b"test", os.urandom(3293), os.urandom(100))

    def test_verify_invalid_signature_size(self):
        dil = DilithiumSign(level=3)
        vk, _ = dil.keygen()
        with pytest.raises(ValueError, match="Invalid signature size"):
            dil.verify(b"test", os.urandom(100), vk)


class TestQuantumResistantCrypto:
    def test_initialization_defaults_to_hybrid(self):
        crypto = QuantumResistantCrypto()
        assert crypto.hybrid_mode is True

    def test_initialization_hybrid_false(self):
        crypto = QuantumResistantCrypto(hybrid_mode=False)
        assert crypto.hybrid_mode is False

    def test_generate_kem_keys(self):
        crypto = QuantumResistantCrypto()
        pk, sk = crypto.generate_kem_keys()
        assert len(pk) == 1184
        assert len(sk) == 2400

    def test_generate_signature_keys(self):
        crypto = QuantumResistantCrypto()
        vk, sk = crypto.generate_signature_keys()
        assert len(vk) == 1952
        assert len(sk) == 4000

    def test_hybrid_encrypt_decrypt_roundtrip(self):
        crypto = QuantumResistantCrypto()
        pk, sk = crypto.generate_kem_keys()
        plaintext = b"Secret quantum-resistant message"
        
        ciphertext = crypto.hybrid_encrypt(plaintext, pk)
        decrypted = crypto.hybrid_decrypt(ciphertext, sk)
        
        assert decrypted == plaintext

    def test_hybrid_encrypt_without_hybrid_mode(self):
        crypto = QuantumResistantCrypto(hybrid_mode=False)
        pk, _ = crypto.generate_kem_keys()
        with pytest.raises(RuntimeError, match="Hybrid mode is not enabled"):
            crypto.hybrid_encrypt(b"test", pk)

    def test_hybrid_decrypt_without_hybrid_mode(self):
        crypto = QuantumResistantCrypto(hybrid_mode=False)
        _, sk = crypto.generate_kem_keys()
        with pytest.raises(RuntimeError, match="Hybrid mode is not enabled"):
            crypto.hybrid_decrypt(b"test", sk)

    def test_hybrid_decrypt_malformed_ciphertext(self):
        crypto = QuantumResistantCrypto()
        _, sk = crypto.generate_kem_keys()
        with pytest.raises(ValueError, match="Malformed combined ciphertext"):
            crypto.hybrid_decrypt(os.urandom(50), sk)

    def test_hybrid_decrypt_invalid_authentication(self):
        crypto = QuantumResistantCrypto()
        pk, sk = crypto.generate_kem_keys()
        plaintext = b"Original message"
        
        ciphertext = crypto.hybrid_encrypt(plaintext, pk)
        tampered = bytearray(ciphertext)
        tampered[-1] ^= 0xFF
        
        with pytest.raises(InvalidTag):
            crypto.hybrid_decrypt(bytes(tampered), sk)

    def test_sign_and_verify(self):
        crypto = QuantumResistantCrypto()
        vk, sk = crypto.generate_signature_keys()
        message = b"Important message"
        
        signature = crypto.sign(message, sk)
        assert crypto.verify(message, signature, vk) is True

    def test_sign_returns_correct_size(self):
        crypto = QuantumResistantCrypto()
        _, sk = crypto.generate_signature_keys()
        sig = crypto.sign(b"test", sk)
        assert len(sig) == 3293
