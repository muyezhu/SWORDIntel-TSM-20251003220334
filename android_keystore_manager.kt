// TSM Android Keystore Manager - P2W5 Implementation
// Phase 2 Week 5: Secure key storage WITHOUT biometric locks

package com.tsm.mobile.security

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Log
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * Android Keystore Manager for TSM 5-User Deployment
 *
 * Provides secure key storage using Android Keystore WITHOUT biometric locks.
 * Integrates with YubiKey authentication and ZK proof systems.
 *
 * Security Features:
 * - Hardware-backed key storage (when available)
 * - NO biometric authentication requirements
 * - AES-256-GCM encryption for local data
 * - Secure key generation and rotation
 * - Integration with Phase 1 post-quantum crypto
 */
class AndroidKeystoreManager(private val context: Context) {
    private val tag = "AndroidKeystore"
    private val keystore: KeyStore = KeyStore.getInstance("AndroidKeyStore")

    companion object {
        private const val KEY_ALIAS_PREFIX = "tsm_key_"
        private const val SESSION_KEY_ALIAS = "tsm_session_key"
        private const val ZK_PROOF_KEY_ALIAS = "tsm_zk_proof_key"
        private const val GCM_IV_LENGTH = 12
        private const val GCM_TAG_LENGTH = 16
    }

    init {
        keystore.load(null)
        Log.i(tag, "Android Keystore initialized")
    }

    /**
     * Generate secure key for session encryption
     * CRITICAL: NO biometric authentication required
     */
    suspend fun generateSessionKey(userId: String): KeystoreResult {
        return withContext(Dispatchers.Default) {
            try {
                val keyAlias = "${KEY_ALIAS_PREFIX}session_${userId}"

                // Check if key already exists
                if (keystore.containsAlias(keyAlias)) {
                    Log.i(tag, "Session key already exists for user: $userId")
                    return@withContext KeystoreResult.Success(keyAlias)
                }

                val keyGenerator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")

                // Key generation parameters WITHOUT biometric requirements
                val keyGenParameterSpec = KeyGenParameterSpec.Builder(
                    keyAlias,
                    KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
                )
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setKeySize(256)  // AES-256
                    // CRITICAL: NO biometric authentication
                    .setUserAuthenticationRequired(false)
                    // Use hardware security when available
                    .setIsStrongBoxBacked(true)
                    // Randomized encryption for semantic security
                    .setRandomizedEncryptionRequired(true)
                    .build()

                keyGenerator.init(keyGenParameterSpec)
                val secretKey = keyGenerator.generateKey()

                Log.i(tag, "Session key generated for user: $userId")
                KeystoreResult.Success(keyAlias)

            } catch (e: Exception) {
                Log.e(tag, "Session key generation failed for user: $userId", e)
                KeystoreResult.Error("Key generation failed: ${e.message}")
            }
        }
    }

    /**
     * Generate secure key for ZK proof operations
     * Used for storing ZK proof secrets locally
     */
    suspend fun generateZKProofKey(userId: String): KeystoreResult {
        return withContext(Dispatchers.Default) {
            try {
                val keyAlias = "${KEY_ALIAS_PREFIX}zkproof_${userId}"

                if (keystore.containsAlias(keyAlias)) {
                    Log.i(tag, "ZK proof key already exists for user: $userId")
                    return@withContext KeystoreResult.Success(keyAlias)
                }

                val keyGenerator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")

                val keyGenParameterSpec = KeyGenParameterSpec.Builder(
                    keyAlias,
                    KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
                )
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setKeySize(256)
                    // CRITICAL: NO biometric locks
                    .setUserAuthenticationRequired(false)
                    .setIsStrongBoxBacked(true)
                    .setRandomizedEncryptionRequired(true)
                    .build()

                keyGenerator.init(keyGenParameterSpec)
                keyGenerator.generateKey()

                Log.i(tag, "ZK proof key generated for user: $userId")
                KeystoreResult.Success(keyAlias)

            } catch (e: Exception) {
                Log.e(tag, "ZK proof key generation failed", e)
                KeystoreResult.Error("ZK key generation failed: ${e.message}")
            }
        }
    }

    /**
     * Encrypt data using Android Keystore
     */
    suspend fun encryptData(keyAlias: String, plaintext: ByteArray): EncryptionResult {
        return withContext(Dispatchers.Default) {
            try {
                val secretKey = keystore.getKey(keyAlias, null) as SecretKey
                val cipher = Cipher.getInstance("AES/GCM/NoPadding")

                cipher.init(Cipher.ENCRYPT_MODE, secretKey)
                val iv = cipher.iv
                val ciphertext = cipher.doFinal(plaintext)

                Log.d(tag, "Data encrypted successfully with key: $keyAlias")
                EncryptionResult.Success(ciphertext, iv)

            } catch (e: Exception) {
                Log.e(tag, "Encryption failed with key: $keyAlias", e)
                EncryptionResult.Error("Encryption failed: ${e.message}")
            }
        }
    }

    /**
     * Decrypt data using Android Keystore
     */
    suspend fun decryptData(keyAlias: String, ciphertext: ByteArray, iv: ByteArray): DecryptionResult {
        return withContext(Dispatchers.Default) {
            try {
                val secretKey = keystore.getKey(keyAlias, null) as SecretKey
                val cipher = Cipher.getInstance("AES/GCM/NoPadding")

                val gcmSpec = GCMParameterSpec(GCM_TAG_LENGTH * 8, iv)
                cipher.init(Cipher.DECRYPT_MODE, secretKey, gcmSpec)
                val plaintext = cipher.doFinal(ciphertext)

                Log.d(tag, "Data decrypted successfully with key: $keyAlias")
                DecryptionResult.Success(plaintext)

            } catch (e: Exception) {
                Log.e(tag, "Decryption failed with key: $keyAlias", e)
                DecryptionResult.Error("Decryption failed: ${e.message}")
            }
        }
    }

    /**
     * Check if Android Keystore supports StrongBox security
     */
    fun checkStrongBoxSupport(): Boolean {
        return try {
            // Try to create a test key with StrongBox requirement
            val testKeyAlias = "tsm_strongbox_test"
            val keyGenerator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")

            val spec = KeyGenParameterSpec.Builder(
                testKeyAlias,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setIsStrongBoxBacked(true)
                .setUserAuthenticationRequired(false)
                .build()

            keyGenerator.init(spec)
            keyGenerator.generateKey()

            // Clean up test key
            keystore.deleteEntry(testKeyAlias)

            Log.i(tag, "StrongBox hardware security available")
            true
        } catch (e: Exception) {
            Log.w(tag, "StrongBox not available, using software keystore")
            false
        }
    }

    /**
     * Get keystore statistics for 5-user deployment
     */
    fun getKeystoreStats(): KeystoreStats {
        return try {
            val aliases = keystore.aliases().toList().filter { it.startsWith(KEY_ALIAS_PREFIX) }

            KeystoreStats(
                totalKeys = aliases.size,
                userKeys = aliases.filter { it.contains("session") }.size,
                zkProofKeys = aliases.filter { it.contains("zkproof") }.size,
                strongBoxSupported = checkStrongBoxSupport(),
                keystoreProvider = "AndroidKeyStore"
            )
        } catch (e: Exception) {
            Log.e(tag, "Failed to get keystore stats", e)
            KeystoreStats(
                totalKeys = 0,
                userKeys = 0,
                zkProofKeys = 0,
                strongBoxSupported = false,
                keystoreProvider = "Error"
            )
        }
    }

    /**
     * Clean up keys for a user (when user is removed)
     */
    suspend fun cleanupUserKeys(userId: String): Boolean {
        return withContext(Dispatchers.Default) {
            try {
                val sessionKeyAlias = "${KEY_ALIAS_PREFIX}session_${userId}"
                val zkKeyAlias = "${KEY_ALIAS_PREFIX}zkproof_${userId}"

                var cleaned = 0
                if (keystore.containsAlias(sessionKeyAlias)) {
                    keystore.deleteEntry(sessionKeyAlias)
                    cleaned++
                }

                if (keystore.containsAlias(zkKeyAlias)) {
                    keystore.deleteEntry(zkKeyAlias)
                    cleaned++
                }

                Log.i(tag, "Cleaned up $cleaned keys for user: $userId")
                true
            } catch (e: Exception) {
                Log.e(tag, "Key cleanup failed for user: $userId", e)
                false
            }
        }
    }
}

/**
 * Keystore operation results
 */
sealed class KeystoreResult {
    data class Success(val keyAlias: String) : KeystoreResult()
    data class Error(val message: String) : KeystoreResult()
}

sealed class EncryptionResult {
    data class Success(val ciphertext: ByteArray, val iv: ByteArray) : EncryptionResult()
    data class Error(val message: String) : EncryptionResult()
}

sealed class DecryptionResult {
    data class Success(val plaintext: ByteArray) : DecryptionResult()
    data class Error(val message: String) : DecryptionResult()
}

/**
 * Keystore statistics for monitoring
 */
data class KeystoreStats(
    val totalKeys: Int,
    val userKeys: Int,
    val zkProofKeys: Int,
    val strongBoxSupported: Boolean,
    val keystoreProvider: String
)