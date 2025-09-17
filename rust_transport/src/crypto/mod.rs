//! Quantum-resistant cryptography module with Intel hardware acceleration

use std::sync::Arc;
use ring::{aead, rand, pbkdf2, digest};
use tokio::sync::RwLock;
use crate::{TSMResult, TSMTransportError};
use crate::ffi::IntelAESAccelerator;

/// Cryptographic operation result
#[derive(Debug, Clone)]
pub struct CryptoResult {
    /// Processed data
    pub data: Vec<u8>,
    /// Nonce/IV used
    pub nonce: Vec<u8>,
    /// Tag for authentication (for encryption)
    pub tag: Option<Vec<u8>>,
    /// Algorithm used
    pub algorithm: CryptoAlgorithm,
    /// Processing time in microseconds
    pub duration_us: u64,
}

/// Available cryptographic algorithms
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum CryptoAlgorithm {
    /// AES-256-GCM with Intel AES-NI
    AES256GCMIntel,
    /// ChaCha20-Poly1305
    ChaCha20Poly1305,
    /// Kyber post-quantum key encapsulation
    KyberPQC,
    /// Dilithium post-quantum signatures
    DilithiumPQC,
    /// Hybrid classical+post-quantum
    HybridPQC,
}

/// Quantum-resistant cryptography engine
pub struct QuantumResistantCrypto {
    intel_aes: Arc<IntelAESAccelerator>,
    aes_key: Arc<RwLock<Option<[u8; 32]>>>,
    chacha_key: Arc<RwLock<Option<[u8; 32]>>>,
    kyber_keypair: Arc<RwLock<Option<KyberKeyPair>>>,
    dilithium_keypair: Arc<RwLock<Option<DilithiumKeyPair>>>,
    rng: Arc<dyn rand::SecureRandom + Send + Sync>,
    metrics: Arc<RwLock<CryptoMetrics>>,
}

/// Kyber key pair for post-quantum key exchange
#[derive(Debug, Clone)]
pub struct KyberKeyPair {
    public_key: Vec<u8>,
    private_key: Vec<u8>,
}

/// Dilithium key pair for post-quantum signatures
#[derive(Debug, Clone)]
pub struct DilithiumKeyPair {
    public_key: Vec<u8>,
    private_key: Vec<u8>,
}

/// Cryptographic performance metrics
#[derive(Debug, Default, Clone)]
pub struct CryptoMetrics {
    pub total_encryptions: u64,
    pub total_decryptions: u64,
    pub total_signatures: u64,
    pub total_verifications: u64,
    pub total_key_exchanges: u64,
    pub total_time_us: u64,
    pub avg_encryption_time_us: f64,
    pub avg_decryption_time_us: f64,
    pub throughput_mbps: f64,
}

impl QuantumResistantCrypto {
    /// Create new quantum-resistant crypto engine with hardware acceleration
    pub fn new_with_hardware_acceleration() -> TSMResult<Self> {
        let intel_aes = Arc::new(IntelAESAccelerator::new()?);
        let rng = Arc::new(rand::SystemRandom::new());

        Ok(Self {
            intel_aes,
            aes_key: Arc::new(RwLock::new(None)),
            chacha_key: Arc::new(RwLock::new(None)),
            kyber_keypair: Arc::new(RwLock::new(None)),
            dilithium_keypair: Arc::new(RwLock::new(None)),
            rng,
            metrics: Arc::new(RwLock::new(CryptoMetrics::default())),
        })
    }

    /// Initialize with password-derived keys
    pub async fn initialize_with_password(&self, password: &str, salt: &[u8]) -> TSMResult<()> {
        if salt.len() < 16 {
            return Err(TSMTransportError::InvalidInput("Salt must be at least 16 bytes".to_string()));
        }

        // Derive AES key
        let mut aes_key = [0u8; 32];
        pbkdf2::derive(
            pbkdf2::PBKDF2_HMAC_SHA256,
            std::num::NonZeroU32::new(100_000).unwrap(),
            salt,
            password.as_bytes(),
            &mut aes_key,
        );

        // Derive ChaCha20 key
        let mut chacha_key = [0u8; 32];
        pbkdf2::derive(
            pbkdf2::PBKDF2_HMAC_SHA256,
            std::num::NonZeroU32::new(100_000).unwrap(),
            &[salt, b"chacha"].concat(),
            password.as_bytes(),
            &mut chacha_key,
        );

        *self.aes_key.write().await = Some(aes_key);
        *self.chacha_key.write().await = Some(chacha_key);

        // Generate post-quantum key pairs
        self.generate_kyber_keypair().await?;
        self.generate_dilithium_keypair().await?;

        Ok(())
    }

    /// Encrypt data with optimal algorithm selection
    pub async fn encrypt(&self, data: &[u8]) -> TSMResult<CryptoResult> {
        let start_time = std::time::Instant::now();

        let result = if data.len() > 64 * 1024 {
            // Use Intel AES-NI for large data
            self.encrypt_with_intel_aes(data).await?
        } else {
            // Use ChaCha20-Poly1305 for smaller data (better performance on some CPUs)
            self.encrypt_with_chacha20(data).await?
        };

        let duration_us = start_time.elapsed().as_micros() as u64;

        let crypto_result = CryptoResult {
            data: result.0,
            nonce: result.1,
            tag: result.2,
            algorithm: result.3,
            duration_us,
        };

        // Update metrics
        let metrics = self.metrics.clone();
        let result_clone = crypto_result.clone();
        tokio::spawn(async move {
            let mut m = metrics.write().await;
            m.update_encryption(&result_clone);
        });

        Ok(crypto_result)
    }

    /// Decrypt data based on algorithm metadata
    pub async fn decrypt(&self, encrypted: &CryptoResult) -> TSMResult<Vec<u8>> {
        let start_time = std::time::Instant::now();

        let result = match encrypted.algorithm {
            CryptoAlgorithm::AES256GCMIntel => {
                self.decrypt_with_intel_aes(&encrypted.data, &encrypted.nonce, encrypted.tag.as_ref()).await?
            }
            CryptoAlgorithm::ChaCha20Poly1305 => {
                self.decrypt_with_chacha20(&encrypted.data, &encrypted.nonce).await?
            }
            _ => return Err(TSMTransportError::CryptoError("Unsupported decryption algorithm".to_string())),
        };

        let duration_us = start_time.elapsed().as_micros() as u64;

        // Update metrics
        let metrics = self.metrics.clone();
        tokio::spawn(async move {
            let mut m = metrics.write().await;
            m.update_decryption(duration_us);
        });

        Ok(result)
    }

    /// Encrypt with Intel AES-NI hardware acceleration
    async fn encrypt_with_intel_aes(&self, data: &[u8]) -> TSMResult<(Vec<u8>, Vec<u8>, Option<Vec<u8>>, CryptoAlgorithm)> {
        let key_guard = self.aes_key.read().await;
        let key = key_guard.as_ref().ok_or_else(|| {
            TSMTransportError::CryptoError("AES key not initialized".to_string())
        })?;

        // Generate random nonce
        let mut nonce = vec![0u8; 12];
        self.rng.fill(&mut nonce).map_err(|_| {
            TSMTransportError::CryptoError("Failed to generate nonce".to_string())
        })?;

        // Use Intel AES-NI for encryption
        let encrypted = self.intel_aes.encrypt(data, key)?;

        // For demo purposes, we'll simulate GCM mode
        // Real implementation would use proper GCM with authentication tag
        let tag = self.compute_auth_tag(&encrypted, &nonce, key)?;

        Ok((encrypted, nonce, Some(tag), CryptoAlgorithm::AES256GCMIntel))
    }

    /// Decrypt with Intel AES-NI hardware acceleration
    async fn decrypt_with_intel_aes(&self, data: &[u8], nonce: &[u8], tag: Option<&Vec<u8>>) -> TSMResult<Vec<u8>> {
        let key_guard = self.aes_key.read().await;
        let key = key_guard.as_ref().ok_or_else(|| {
            TSMTransportError::CryptoError("AES key not initialized".to_string())
        })?;

        // Verify authentication tag
        if let Some(expected_tag) = tag {
            let computed_tag = self.compute_auth_tag(data, nonce, key)?;
            if expected_tag != &computed_tag {
                return Err(TSMTransportError::CryptoError("Authentication tag verification failed".to_string()));
            }
        }

        self.intel_aes.decrypt(data, key)
    }

    /// Encrypt with ChaCha20-Poly1305
    async fn encrypt_with_chacha20(&self, data: &[u8]) -> TSMResult<(Vec<u8>, Vec<u8>, Option<Vec<u8>>, CryptoAlgorithm)> {
        let key_guard = self.chacha_key.read().await;
        let key = key_guard.as_ref().ok_or_else(|| {
            TSMTransportError::CryptoError("ChaCha20 key not initialized".to_string())
        })?;

        // Generate random nonce
        let mut nonce = vec![0u8; 12];
        self.rng.fill(&mut nonce).map_err(|_| {
            TSMTransportError::CryptoError("Failed to generate nonce".to_string())
        })?;

        // Create ChaCha20-Poly1305 key
        let unbound_key = aead::UnboundKey::new(&aead::CHACHA20_POLY1305, key)
            .map_err(|_| TSMTransportError::CryptoError("Failed to create ChaCha20 key".to_string()))?;

        let key = aead::LessSafeKey::new(unbound_key);

        // Encrypt with associated data
        let mut in_out = data.to_vec();
        let tag = key.seal_in_place_append_tag(
            aead::Nonce::assume_unique_for_key(nonce.clone().try_into().unwrap()),
            aead::Aad::empty(),
            &mut in_out,
        ).map_err(|_| TSMTransportError::CryptoError("ChaCha20 encryption failed".to_string()))?;

        // Split data and tag
        let tag_len = tag.as_ref().len();
        let encrypted_data = in_out[..in_out.len() - tag_len].to_vec();
        let tag_vec = in_out[in_out.len() - tag_len..].to_vec();

        Ok((encrypted_data, nonce, Some(tag_vec), CryptoAlgorithm::ChaCha20Poly1305))
    }

    /// Decrypt with ChaCha20-Poly1305
    async fn decrypt_with_chacha20(&self, data: &[u8], nonce: &[u8]) -> TSMResult<Vec<u8>> {
        let key_guard = self.chacha_key.read().await;
        let key = key_guard.as_ref().ok_or_else(|| {
            TSMTransportError::CryptoError("ChaCha20 key not initialized".to_string())
        })?;

        // Create ChaCha20-Poly1305 key
        let unbound_key = aead::UnboundKey::new(&aead::CHACHA20_POLY1305, key)
            .map_err(|_| TSMTransportError::CryptoError("Failed to create ChaCha20 key".to_string()))?;

        let key = aead::LessSafeKey::new(unbound_key);

        // Decrypt
        let mut in_out = data.to_vec();
        let decrypted = key.open_in_place(
            aead::Nonce::assume_unique_for_key(nonce.try_into().unwrap()),
            aead::Aad::empty(),
            &mut in_out,
        ).map_err(|_| TSMTransportError::CryptoError("ChaCha20 decryption failed".to_string()))?;

        Ok(decrypted.to_vec())
    }

    /// Generate Kyber post-quantum key pair
    async fn generate_kyber_keypair(&self) -> TSMResult<()> {
        // Placeholder for Kyber implementation
        // Real implementation would use the pqc-kyber crate
        let public_key = vec![0u8; 1568]; // Kyber-1024 public key size
        let private_key = vec![0u8; 3168]; // Kyber-1024 private key size

        let keypair = KyberKeyPair {
            public_key,
            private_key,
        };

        *self.kyber_keypair.write().await = Some(keypair);
        Ok(())
    }

    /// Generate Dilithium post-quantum key pair
    async fn generate_dilithium_keypair(&self) -> TSMResult<()> {
        // Placeholder for Dilithium implementation
        // Real implementation would use the dilithium crate
        let public_key = vec![0u8; 1952]; // Dilithium-5 public key size
        let private_key = vec![0u8; 4864]; // Dilithium-5 private key size

        let keypair = DilithiumKeyPair {
            public_key,
            private_key,
        };

        *self.dilithium_keypair.write().await = Some(keypair);
        Ok(())
    }

    /// Compute authentication tag (simplified for demo)
    fn compute_auth_tag(&self, data: &[u8], nonce: &[u8], key: &[u8]) -> TSMResult<Vec<u8>> {
        let mut context = digest::Context::new(&digest::SHA256);
        context.update(data);
        context.update(nonce);
        context.update(key);
        let digest = context.finish();
        Ok(digest.as_ref()[..16].to_vec()) // Take first 16 bytes as tag
    }

    /// Get current performance metrics
    pub async fn get_metrics(&self) -> CryptoMetrics {
        self.metrics.read().await.clone()
    }

    /// Perform post-quantum key exchange
    pub async fn pq_key_exchange(&self, peer_public_key: &[u8]) -> TSMResult<Vec<u8>> {
        let kyber_guard = self.kyber_keypair.read().await;
        let _keypair = kyber_guard.as_ref().ok_or_else(|| {
            TSMTransportError::CryptoError("Kyber keypair not initialized".to_string())
        })?;

        // Placeholder for Kyber key exchange
        // Real implementation would perform actual Kyber encapsulation/decapsulation
        let mut shared_secret = vec![0u8; 32];
        self.rng.fill(&mut shared_secret).map_err(|_| {
            TSMTransportError::CryptoError("Failed to generate shared secret".to_string())
        })?;

        // Mix with peer public key for demonstration
        for (i, &byte) in peer_public_key.iter().enumerate().take(32) {
            shared_secret[i] ^= byte;
        }

        Ok(shared_secret)
    }

    /// Create post-quantum digital signature
    pub async fn pq_sign(&self, message: &[u8]) -> TSMResult<Vec<u8>> {
        let dilithium_guard = self.dilithium_keypair.read().await;
        let _keypair = dilithium_guard.as_ref().ok_or_else(|| {
            TSMTransportError::CryptoError("Dilithium keypair not initialized".to_string())
        })?;

        // Placeholder for Dilithium signature
        // Real implementation would create actual Dilithium signature
        let mut signature = vec![0u8; 4595]; // Dilithium-5 signature size

        // Simple hash-based signature for demonstration
        let hash = digest::digest(&digest::SHA256, message);
        signature[..32].copy_from_slice(hash.as_ref());

        Ok(signature)
    }

    /// Verify post-quantum digital signature
    pub async fn pq_verify(&self, message: &[u8], signature: &[u8], public_key: &[u8]) -> TSMResult<bool> {
        if signature.len() < 32 || public_key.len() < 32 {
            return Ok(false);
        }

        // Placeholder verification
        let hash = digest::digest(&digest::SHA256, message);
        Ok(hash.as_ref() == &signature[..32])
    }
}

impl CryptoMetrics {
    /// Update encryption metrics
    fn update_encryption(&mut self, result: &CryptoResult) {
        self.total_encryptions += 1;
        self.total_time_us += result.duration_us;
        self.avg_encryption_time_us = self.total_time_us as f64 / self.total_encryptions as f64;
        self.update_throughput();
    }

    /// Update decryption metrics
    fn update_decryption(&mut self, duration_us: u64) {
        self.total_decryptions += 1;
        self.total_time_us += duration_us;
        self.avg_decryption_time_us = self.total_time_us as f64 / self.total_decryptions as f64;
        self.update_throughput();
    }

    /// Update throughput calculation
    fn update_throughput(&mut self) {
        if self.total_time_us > 0 {
            let total_ops = self.total_encryptions + self.total_decryptions;
            self.throughput_mbps = (total_ops as f64 * 1_000_000.0) / self.total_time_us as f64;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_encryption_decryption() {
        let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
        crypto.initialize_with_password("test_password", b"test_salt_16byte").await.unwrap();

        let test_data = b"Hello, World! This is a test message for encryption.";
        let encrypted = crypto.encrypt(test_data).await.unwrap();
        let decrypted = crypto.decrypt(&encrypted).await.unwrap();

        assert_eq!(test_data, &decrypted[..]);
    }

    #[tokio::test]
    async fn test_post_quantum_operations() {
        let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
        crypto.initialize_with_password("test_password", b"test_salt_16byte").await.unwrap();

        // Test key exchange
        let peer_public_key = vec![0x42u8; 32];
        let shared_secret = crypto.pq_key_exchange(&peer_public_key).await.unwrap();
        assert_eq!(shared_secret.len(), 32);

        // Test signing and verification
        let message = b"Test message for signing";
        let signature = crypto.pq_sign(message).await.unwrap();
        let is_valid = crypto.pq_verify(message, &signature, &peer_public_key).await.unwrap();
        assert!(is_valid);
    }
}