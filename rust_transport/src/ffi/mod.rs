//! FFI bindings for Intel hardware optimizations and C/C++ integration

use std::ffi::{CStr, CString};
use std::os::raw::{c_char, c_int, c_uint, c_void};
use crate::{TSMResult, TSMTransportError};

// Include manual bindings
mod bindings;
use bindings::*;

/// Safe wrapper for Intel AES-NI acceleration
pub struct IntelAESAccelerator {
    context: *mut c_void,
}

impl IntelAESAccelerator {
    /// Create new AES accelerator with Intel hardware optimization
    pub fn new() -> TSMResult<Self> {
        unsafe {
            let context = intel_aes_init();
            if context.is_null() {
                return Err(TSMTransportError::FFIError(
                    "Failed to initialize Intel AES accelerator".to_string()
                ));
            }
            Ok(Self { context })
        }
    }

    /// Encrypt data using Intel AES-NI instructions
    pub fn encrypt(&self, data: &[u8], key: &[u8]) -> TSMResult<Vec<u8>> {
        if key.len() != 32 {
            return Err(TSMTransportError::InvalidInput(
                "AES key must be 32 bytes".to_string()
            ));
        }

        let mut output = vec![0u8; data.len() + 16]; // Add padding
        let mut output_len = 0u32;

        unsafe {
            let result = intel_aes_encrypt(
                self.context,
                data.as_ptr(),
                data.len() as c_uint,
                key.as_ptr(),
                output.as_mut_ptr(),
                &mut output_len,
            );

            if result != 0 {
                return Err(TSMTransportError::CryptoError(
                    format!("Intel AES encryption failed with code: {}", result)
                ));
            }
        }

        output.truncate(output_len as usize);
        Ok(output)
    }

    /// Decrypt data using Intel AES-NI instructions
    pub fn decrypt(&self, data: &[u8], key: &[u8]) -> TSMResult<Vec<u8>> {
        if key.len() != 32 {
            return Err(TSMTransportError::InvalidInput(
                "AES key must be 32 bytes".to_string()
            ));
        }

        let mut output = vec![0u8; data.len()];
        let mut output_len = 0u32;

        unsafe {
            let result = intel_aes_decrypt(
                self.context,
                data.as_ptr(),
                data.len() as c_uint,
                key.as_ptr(),
                output.as_mut_ptr(),
                &mut output_len,
            );

            if result != 0 {
                return Err(TSMTransportError::CryptoError(
                    format!("Intel AES decryption failed with code: {}", result)
                ));
            }
        }

        output.truncate(output_len as usize);
        Ok(output)
    }
}

impl Drop for IntelAESAccelerator {
    fn drop(&mut self) {
        unsafe {
            if !self.context.is_null() {
                intel_aes_cleanup(self.context);
            }
        }
    }
}

unsafe impl Send for IntelAESAccelerator {}
unsafe impl Sync for IntelAESAccelerator {}

/// Safe wrapper for Intel AVX-512 optimization
pub struct IntelAVX512Optimizer {
    context: *mut c_void,
}

impl IntelAVX512Optimizer {
    /// Create new AVX-512 optimizer
    pub fn new() -> TSMResult<Self> {
        unsafe {
            let context = intel_avx512_init();
            if context.is_null() {
                return Err(TSMTransportError::FFIError(
                    "Failed to initialize Intel AVX-512 optimizer".to_string()
                ));
            }
            Ok(Self { context })
        }
    }

    /// Perform vectorized compression with AVX-512
    pub fn vectorized_compress(&self, data: &[u8]) -> TSMResult<Vec<u8>> {
        let mut output = vec![0u8; data.len() * 2]; // Conservative estimate
        let mut output_len = 0u32;

        unsafe {
            let result = intel_avx512_compress(
                self.context,
                data.as_ptr(),
                data.len() as c_uint,
                output.as_mut_ptr(),
                &mut output_len,
            );

            if result != 0 {
                return Err(TSMTransportError::CompressionError(
                    format!("Intel AVX-512 compression failed with code: {}", result)
                ));
            }
        }

        output.truncate(output_len as usize);
        Ok(output)
    }

    /// Perform vectorized decompression with AVX-512
    pub fn vectorized_decompress(&self, data: &[u8], original_size: usize) -> TSMResult<Vec<u8>> {
        let mut output = vec![0u8; original_size];
        let mut output_len = 0u32;

        unsafe {
            let result = intel_avx512_decompress(
                self.context,
                data.as_ptr(),
                data.len() as c_uint,
                output.as_mut_ptr(),
                &mut output_len,
            );

            if result != 0 {
                return Err(TSMTransportError::CompressionError(
                    format!("Intel AVX-512 decompression failed with code: {}", result)
                ));
            }
        }

        output.truncate(output_len as usize);
        Ok(output)
    }

    /// Perform parallel hash computation with AVX-512
    pub fn parallel_hash(&self, data: &[u8]) -> TSMResult<[u8; 32]> {
        let mut hash = [0u8; 32];

        unsafe {
            let result = intel_avx512_hash(
                self.context,
                data.as_ptr(),
                data.len() as c_uint,
                hash.as_mut_ptr(),
            );

            if result != 0 {
                return Err(TSMTransportError::CryptoError(
                    format!("Intel AVX-512 hash failed with code: {}", result)
                ));
            }
        }

        Ok(hash)
    }
}

impl Drop for IntelAVX512Optimizer {
    fn drop(&mut self) {
        unsafe {
            if !self.context.is_null() {
                intel_avx512_cleanup(self.context);
            }
        }
    }
}

unsafe impl Send for IntelAVX512Optimizer {}
unsafe impl Sync for IntelAVX512Optimizer {}

/// Safe wrapper for Intel HSM steganography
pub struct IntelHSMSteganography {
    context: *mut c_void,
}

impl IntelHSMSteganography {
    /// Create new HSM steganography engine
    pub fn new() -> TSMResult<Self> {
        unsafe {
            let context = intel_hsm_init();
            if context.is_null() {
                return Err(TSMTransportError::FFIError(
                    "Failed to initialize Intel HSM steganography".to_string()
                ));
            }
            Ok(Self { context })
        }
    }

    /// Embed data using hardware-accelerated steganography
    pub fn embed_data(&self, cover: &[u8], secret: &[u8]) -> TSMResult<Vec<u8>> {
        let mut output = vec![0u8; cover.len() + secret.len()];
        let mut output_len = 0u32;

        unsafe {
            let result = intel_hsm_embed(
                self.context,
                cover.as_ptr(),
                cover.len() as c_uint,
                secret.as_ptr(),
                secret.len() as c_uint,
                output.as_mut_ptr(),
                &mut output_len,
            );

            if result != 0 {
                return Err(TSMTransportError::SteganographyError(
                    format!("Intel HSM embed failed with code: {}", result)
                ));
            }
        }

        output.truncate(output_len as usize);
        Ok(output)
    }

    /// Extract data using hardware-accelerated steganography
    pub fn extract_data(&self, stego: &[u8]) -> TSMResult<Vec<u8>> {
        let mut output = vec![0u8; stego.len()];
        let mut output_len = 0u32;

        unsafe {
            let result = intel_hsm_extract(
                self.context,
                stego.as_ptr(),
                stego.len() as c_uint,
                output.as_mut_ptr(),
                &mut output_len,
            );

            if result != 0 {
                return Err(TSMTransportError::SteganographyError(
                    format!("Intel HSM extract failed with code: {}", result)
                ));
            }
        }

        output.truncate(output_len as usize);
        Ok(output)
    }
}

impl Drop for IntelHSMSteganography {
    fn drop(&mut self) {
        unsafe {
            if !self.context.is_null() {
                intel_hsm_cleanup(self.context);
            }
        }
    }
}

unsafe impl Send for IntelHSMSteganography {}
unsafe impl Sync for IntelHSMSteganography {}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_intel_aes_accelerator() {
        let accelerator = IntelAESAccelerator::new().unwrap();
        let data = b"Hello, World! This is a test message for encryption.";
        let key = &[0u8; 32];

        let encrypted = accelerator.encrypt(data, key).unwrap();
        let decrypted = accelerator.decrypt(&encrypted, key).unwrap();

        assert_eq!(data, &decrypted[..]);
    }

    #[test]
    fn test_intel_avx512_optimizer() {
        let optimizer = IntelAVX512Optimizer::new().unwrap();
        let data = b"This is test data for AVX-512 compression testing with sufficient length to trigger vectorization optimizations.";

        let compressed = optimizer.vectorized_compress(data).unwrap();
        let decompressed = optimizer.vectorized_decompress(&compressed, data.len()).unwrap();

        assert_eq!(data, &decompressed[..]);
    }

    #[test]
    fn test_intel_hsm_steganography() {
        let hsm = IntelHSMSteganography::new().unwrap();
        let cover = vec![0u8; 1024];
        let secret = b"This is secret data to be hidden";

        let stego = hsm.embed_data(&cover, secret).unwrap();
        let extracted = hsm.extract_data(&stego).unwrap();

        assert_eq!(secret, &extracted[..]);
    }
}