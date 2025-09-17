#ifndef INTEL_BINDINGS_H
#define INTEL_BINDINGS_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

// Intel AES-NI acceleration functions
void* intel_aes_init(void);
int intel_aes_encrypt(void* context, const uint8_t* data, uint32_t data_len,
                      const uint8_t* key, uint8_t* output, uint32_t* output_len);
int intel_aes_decrypt(void* context, const uint8_t* data, uint32_t data_len,
                      const uint8_t* key, uint8_t* output, uint32_t* output_len);
void intel_aes_cleanup(void* context);

// Intel AVX-512 optimization functions
void* intel_avx512_init(void);
int intel_avx512_compress(void* context, const uint8_t* data, uint32_t data_len,
                          uint8_t* output, uint32_t* output_len);
int intel_avx512_decompress(void* context, const uint8_t* data, uint32_t data_len,
                            uint8_t* output, uint32_t* output_len);
int intel_avx512_hash(void* context, const uint8_t* data, uint32_t data_len,
                      uint8_t* hash);
void intel_avx512_cleanup(void* context);

// Intel HSM steganography functions
void* intel_hsm_init(void);
int intel_hsm_embed(void* context, const uint8_t* cover, uint32_t cover_len,
                    const uint8_t* secret, uint32_t secret_len,
                    uint8_t* output, uint32_t* output_len);
int intel_hsm_extract(void* context, const uint8_t* stego, uint32_t stego_len,
                      uint8_t* output, uint32_t* output_len);
void intel_hsm_cleanup(void* context);

#ifdef __cplusplus
}
#endif

#endif // INTEL_BINDINGS_H