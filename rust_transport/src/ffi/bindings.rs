//! Manual FFI bindings for Intel hardware optimizations

use std::os::raw::{c_char, c_int, c_uint, c_void};

extern "C" {
    // Intel AES-NI acceleration functions
    pub fn intel_aes_init() -> *mut c_void;
    pub fn intel_aes_encrypt(
        context: *mut c_void,
        data: *const u8,
        data_len: c_uint,
        key: *const u8,
        output: *mut u8,
        output_len: *mut c_uint,
    ) -> c_int;
    pub fn intel_aes_decrypt(
        context: *mut c_void,
        data: *const u8,
        data_len: c_uint,
        key: *const u8,
        output: *mut u8,
        output_len: *mut c_uint,
    ) -> c_int;
    pub fn intel_aes_cleanup(context: *mut c_void);

    // Intel AVX-512 optimization functions
    pub fn intel_avx512_init() -> *mut c_void;
    pub fn intel_avx512_compress(
        context: *mut c_void,
        data: *const u8,
        data_len: c_uint,
        output: *mut u8,
        output_len: *mut c_uint,
    ) -> c_int;
    pub fn intel_avx512_decompress(
        context: *mut c_void,
        data: *const u8,
        data_len: c_uint,
        output: *mut u8,
        output_len: *mut c_uint,
    ) -> c_int;
    pub fn intel_avx512_hash(
        context: *mut c_void,
        data: *const u8,
        data_len: c_uint,
        hash: *mut u8,
    ) -> c_int;
    pub fn intel_avx512_cleanup(context: *mut c_void);

    // Intel HSM steganography functions
    pub fn intel_hsm_init() -> *mut c_void;
    pub fn intel_hsm_embed(
        context: *mut c_void,
        cover: *const u8,
        cover_len: c_uint,
        secret: *const u8,
        secret_len: c_uint,
        output: *mut u8,
        output_len: *mut c_uint,
    ) -> c_int;
    pub fn intel_hsm_extract(
        context: *mut c_void,
        stego: *const u8,
        stego_len: c_uint,
        output: *mut u8,
        output_len: *mut c_uint,
    ) -> c_int;
    pub fn intel_hsm_cleanup(context: *mut c_void);
}