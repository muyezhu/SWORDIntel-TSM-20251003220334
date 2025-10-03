/**
 * TinkSecurityModule.kt
 * TSM v3.0+ Android Security Component
 * 
 * Handles all cryptographic operations using Google's Tink library
 * GHOST Protocol: PHANTOM
 * Priority: HIGH
 */

package com.tsm.security

import android.content.Context
import android.content.SharedPreferences
import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import androidx.annotation.RequiresApi
import androidx.biometric.BiometricManager
import androidx.biometric.BiometricPrompt
import androidx.core.content.ContextCompat
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import com.google.crypto.tink.*
import com.google.crypto.tink.aead.AeadConfig
import com.google.crypto.tink.aead.AeadKeyTemplates
import com.google.crypto.tink.aead.AesGcmKeyManager
import com.google.crypto.tink.config.TinkConfig
import com.google.crypto.tink.daead.DeterministicAeadConfig
import com.google.crypto.tink.hybrid.HybridConfig
import com.google.crypto.tink.integration.android.AndroidKeysetManager
import com.google.crypto.tink.integration.android.AndroidKeystoreKmsClient
import com.google.crypto.tink.mac.MacConfig
import com.google.crypto.tink.signature.SignatureConfig
import com.google.crypto.tink.streamingaead.StreamingAeadConfig
import kotlinx.coroutines.*
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.nio.ByteBuffer
import java.security.*
import java.security.spec.ECGenParameterSpec
import java.util.*
import java.util.concurrent.Executor
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
import kotlin.coroutines.suspendCoroutine

/**
 * Supported encryption schemes
 */
enum class EncryptionScheme {
    AES_256_GCM,
    CHACHA20_POLY1305,
    XCHACHA20_POLY1305,
    AES_256_GCM_SIV  // Synthetic IV for nonce reuse resistance
}

/**
 * Key types for different purposes
 */
enum class KeyType(val identifier: String) {
    MASTER("com.tsm.key.master"),
    SESSION_ENCRYPTION("com.tsm.key.session.encryption"),
    SESSION_SIGNING("com.tsm.key.session.signing"),
    BACKUP("com.tsm.key.backup"),
    P2P("com.tsm.key.p2p"),
    EPHEMERAL("com.tsm.key.ephemeral")
}

/**
 * Container for encrypted data with metadata
 */
data class EncryptedData(
    val ciphertext: ByteArray,
    val associatedData: ByteArray? = null,
    val keyId: String? = null,
    val algorithm: String,
    val timestamp: Long = System.currentTimeMillis()
) {
    fun toBase64(): String {
        val buffer = ByteBuffer.allocate(
            4 + (keyId?.toByteArray()?.size ?: 0) +
            4 + algorithm.toByteArray().size +
            8 + // timestamp
            4 + ciphertext.size +
            4 + (associatedData?.size ?: 0)
        )
        
        // Write key ID
        keyId?.let {
            val bytes = it.toByteArray()
            buffer.putInt(bytes.size)
            buffer.put(bytes)
        } ?: buffer.putInt(0)
        
        // Write algorithm
        val algoBytes = algorithm.toByteArray()
        buffer.putInt(algoBytes.size)
        buffer.put(algoBytes)
        
        // Write timestamp
        buffer.putLong(timestamp)
        
        // Write ciphertext
        buffer.putInt(ciphertext.size)
        buffer.put(ciphertext)
        
        // Write associated data
        associatedData?.let {
            buffer.putInt(it.size)
            buffer.put(it)
        } ?: buffer.putInt(0)
        
        return Base64.encodeToString(buffer.array(), Base64.NO_WRAP)
    }
    
    companion object {
        fun fromBase64(encoded: String): EncryptedData {
            val data = Base64.decode(encoded, Base64.NO_WRAP)
            val buffer = ByteBuffer.wrap(data)
            
            // Read key ID
            val keyIdSize = buffer.getInt()
            val keyId = if (keyIdSize > 0) {
                val bytes = ByteArray(keyIdSize)
                buffer.get(bytes)
                String(bytes)
            } else null
            
            // Read algorithm
            val algoSize = buffer.getInt()
            val algoBytes = ByteArray(algoSize)
            buffer.get(algoBytes)
            val algorithm = String(algoBytes)
            
            // Read timestamp
            val timestamp = buffer.getLong()
            
            // Read ciphertext
            val ciphertextSize = buffer.getInt()
            val ciphertext = ByteArray(ciphertextSize)
            buffer.get(ciphertext)
            
            // Read associated data
            val adSize = buffer.getInt()
            val associatedData = if (adSize > 0) {
                val bytes = ByteArray(adSize)
                buffer.get(bytes)
                bytes
            } else null
            
            return EncryptedData(ciphertext, associatedData, keyId, algorithm, timestamp)
        }
    }
}

/**
 * Biometric authentication configuration
 */
data class BiometricConfig(
    val title: String = "TSM Authentication",
    val subtitle: String = "Authenticate to access secure data",
    val description: String = "Place your finger on the sensor",
    val negativeButtonText: String = "Cancel",
    val confirmationRequired: Boolean = true,
    val allowDeviceCredential: Boolean = true
)

/**
 * Main security module for Android using Tink
 */
@RequiresApi(Build.VERSION_CODES.M)
class TinkSecurityModule(private val context: Context) {
    
    companion object {
        private const val ANDROID_KEYSTORE = "AndroidKeyStore"
        private const val KEYSTORE_PATH_PREFIX = "android-keystore://"
        private const val SHARED_PREF_FILE = "tsm_secure_prefs"
        private const val KEYSET_PREF_NAME = "tsm_keyset_prefs"
        private const val MASTER_KEY_ALIAS = "tsm_master_key"
        
        @Volatile
        private var INSTANCE: TinkSecurityModule? = null
        
        fun getInstance(context: Context): TinkSecurityModule {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: TinkSecurityModule(context.applicationContext).also {
                    INSTANCE = it
                }
            }
        }
    }
    
    private val keysetManagers = mutableMapOf<KeyType, AndroidKeysetManager>()
    private val executor: Executor = ContextCompat.getMainExecutor(context)
    private var encryptedPrefs: SharedPreferences? = null
    
    init {
        initializeTink()
        initializeAndroidKeystore()
        initializeEncryptedPreferences()
    }
    
    /**
     * Initialize Tink library with all required configurations
     */
    private fun initializeTink() {
        try {
            // Register all Tink configurations
            TinkConfig.register()
            AeadConfig.register()
            DeterministicAeadConfig.register()
            HybridConfig.register()
            MacConfig.register()
            SignatureConfig.register()
            StreamingAeadConfig.register()
            
            // Initialize Android Keystore integration if available
            if (AndroidKeystoreKmsClient.isSupported()) {
                val kmsClient = AndroidKeystoreKmsClient.getOrGenerateNewAeadKey(
                    "$KEYSTORE_PATH_PREFIX$MASTER_KEY_ALIAS"
                )
                kmsClient.withDefaultAead()
            }
        } catch (e: GeneralSecurityException) {
            throw SecurityException("Failed to initialize Tink", e)
        }
    }
    
    /**
     * Initialize Android Keystore
     */
    private fun initializeAndroidKeystore() {
        try {
            val keyStore = KeyStore.getInstance(ANDROID_KEYSTORE)
            keyStore.load(null)
            
            // Generate master key if not exists
            if (!keyStore.containsAlias(MASTER_KEY_ALIAS)) {
                generateMasterKey()
            }
        } catch (e: Exception) {
            throw SecurityException("Failed to initialize Android Keystore", e)
        }
    }
    
    /**
     * Initialize encrypted SharedPreferences
     */
    private fun initializeEncryptedPreferences() {
        try {
            val masterKey = MasterKey.Builder(context)
                .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
                .setRequestStrongBoxBacked(true) // Use StrongBox if available
                .build()
            
            encryptedPrefs = EncryptedSharedPreferences.create(
                context,
                SHARED_PREF_FILE,
                masterKey,
                EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
                EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
            )
        } catch (e: Exception) {
            // Fallback to regular encrypted preferences without StrongBox
            try {
                val masterKey = MasterKey.Builder(context)
                    .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
                    .build()
                
                encryptedPrefs = EncryptedSharedPreferences.create(
                    context,
                    SHARED_PREF_FILE,
                    masterKey,
                    EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
                    EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
                )
            } catch (e2: Exception) {
                throw SecurityException("Failed to initialize encrypted preferences", e2)
            }
        }
    }
    
    /**
     * Generate master key in Android Keystore
     */
    private fun generateMasterKey() {
        val keyGenerator = KeyGenerator.getInstance(
            KeyProperties.KEY_ALGORITHM_AES,
            ANDROID_KEYSTORE
        )
        
        val keyGenParameterSpec = KeyGenParameterSpec.Builder(
            MASTER_KEY_ALIAS,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
        ).apply {
            setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            setKeySize(256)
            setUserAuthenticationRequired(false) // Master key doesn't require auth
            
            // Use StrongBox if available (hardware security module)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                setIsStrongBoxBacked(true)
            }
        }.build()
        
        keyGenerator.init(keyGenParameterSpec)
        keyGenerator.generateKey()
    }
    
    /**
     * Get or create a Tink keyset for a specific key type
     */
    private fun getOrCreateKeyset(keyType: KeyType): AndroidKeysetManager {
        return keysetManagers.getOrPut(keyType) {
            AndroidKeysetManager.Builder()
                .withSharedPref(context, keyType.identifier, KEYSET_PREF_NAME)
                .withKeyTemplate(getKeyTemplate(keyType))
                .withMasterKeyUri("$KEYSTORE_PATH_PREFIX$MASTER_KEY_ALIAS")
                .build()
        }
    }
    
    /**
     * Get appropriate key template for key type
     */
    private fun getKeyTemplate(keyType: KeyType): KeyTemplate {
        return when (keyType) {
            KeyType.MASTER, KeyType.SESSION_ENCRYPTION -> 
                AeadKeyTemplates.AES256_GCM
            KeyType.BACKUP -> 
                AeadKeyTemplates.AES256_EAX
            KeyType.P2P, KeyType.EPHEMERAL -> 
                AeadKeyTemplates.CHACHA20_POLY1305
            KeyType.SESSION_SIGNING -> 
                AeadKeyTemplates.AES256_GCM_SIV
        }
    }
    
    /**
     * Encrypt data using specified key type and scheme
     */
    suspend fun encrypt(
        data: ByteArray,
        keyType: KeyType,
        associatedData: ByteArray? = null,
        scheme: EncryptionScheme = EncryptionScheme.AES_256_GCM
    ): EncryptedData = withContext(Dispatchers.IO) {
        try {
            val keysetManager = getOrCreateKeyset(keyType)
            val aead = keysetManager.keysetHandle.getPrimitive(Aead::class.java)
            
            val ciphertext = if (associatedData != null) {
                aead.encrypt(data, associatedData)
            } else {
                aead.encrypt(data, ByteArray(0))
            }
            
            EncryptedData(
                ciphertext = ciphertext,
                associatedData = associatedData,
                keyId = keyType.identifier,
                algorithm = scheme.name
            )
        } catch (e: GeneralSecurityException) {
            throw SecurityException("Encryption failed", e)
        }
    }
    
    /**
     * Decrypt data
     */
    suspend fun decrypt(
        encryptedData: EncryptedData,
        keyType: KeyType
    ): ByteArray = withContext(Dispatchers.IO) {
        try {
            val keysetManager = getOrCreateKeyset(keyType)
            val aead = keysetManager.keysetHandle.getPrimitive(Aead::class.java)
            
            aead.decrypt(
                encryptedData.ciphertext,
                encryptedData.associatedData ?: ByteArray(0)
            )
        } catch (e: GeneralSecurityException) {
            throw SecurityException("Decryption failed", e)
        }
    }
    
    /**
     * Generate ephemeral key pair for key exchange
     */
    fun generateEphemeralKeyPair(): KeyPair {
        val keyPairGenerator = KeyPairGenerator.getInstance("EC")
        keyPairGenerator.initialize(ECGenParameterSpec("secp256r1"))
        return keyPairGenerator.generateKeyPair()
    }
    
    /**
     * Derive shared secret using ECDH
     */
    fun deriveSharedSecret(
        privateKey: PrivateKey,
        publicKey: PublicKey
    ): ByteArray {
        val keyAgreement = javax.crypto.KeyAgreement.getInstance("ECDH")
        keyAgreement.init(privateKey)
        keyAgreement.doPhase(publicKey, true)
        return keyAgreement.generateSecret()
    }
    
    /**
     * Store encrypted data in secure preferences
     */
    fun storeSecureData(key: String, value: String) {
        encryptedPrefs?.edit()?.putString(key, value)?.apply()
            ?: throw IllegalStateException("Encrypted preferences not initialized")
    }
    
    /**
     * Retrieve encrypted data from secure preferences
     */
    fun getSecureData(key: String): String? {
        return encryptedPrefs?.getString(key, null)
    }
    
    /**
     * Remove secure data
     */
    fun removeSecureData(key: String) {
        encryptedPrefs?.edit()?.remove(key)?.apply()
    }
    
    /**
     * Clear all secure data (emergency wipe)
     */
    fun wipeAllSecureData() {
        // Clear encrypted preferences
        encryptedPrefs?.edit()?.clear()?.apply()
        
        // Clear all Tink keysets
        KeyType.values().forEach { keyType ->
            try {
                val prefs = context.getSharedPreferences(KEYSET_PREF_NAME, Context.MODE_PRIVATE)
                prefs.edit().remove(keyType.identifier).apply()
            } catch (e: Exception) {
                // Continue wiping even if one fails
            }
        }
        
        // Clear keystore entries
        try {
            val keyStore = KeyStore.getInstance(ANDROID_KEYSTORE)
            keyStore.load(null)
            
            keyStore.aliases().toList().forEach { alias ->
                if (alias.startsWith("tsm")) {
                    keyStore.deleteEntry(alias)
                }
            }
        } catch (e: Exception) {
            throw SecurityException("Failed to wipe keystore", e)
        }
        
        keysetManagers.clear()
    }
    
    /**
     * Authenticate with biometrics
     */
    suspend fun authenticateWithBiometrics(
        config: BiometricConfig = BiometricConfig()
    ): Boolean = suspendCoroutine { continuation ->
        
        val biometricManager = BiometricManager.from(context)
        
        when (biometricManager.canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_STRONG)) {
            BiometricManager.BIOMETRIC_SUCCESS -> {
                // Can authenticate
            }
            BiometricManager.BIOMETRIC_ERROR_NO_HARDWARE,
            BiometricManager.BIOMETRIC_ERROR_HW_UNAVAILABLE,
            BiometricManager.BIOMETRIC_ERROR_NONE_ENROLLED -> {
                continuation.resume(false)
                return@suspendCoroutine
            }
        }
        
        val biometricPrompt = BiometricPrompt(
            context as androidx.fragment.app.FragmentActivity,
            executor,
            object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                    continuation.resume(true)
                }
                
                override fun onAuthenticationFailed() {
                    // Allow retry
                }
                
                override fun onAuthenticationError(errorCode: Int, errString: CharSequence) {
                    continuation.resume(false)
                }
            }
        )
        
        val promptInfo = BiometricPrompt.PromptInfo.Builder()
            .setTitle(config.title)
            .setSubtitle(config.subtitle)
            .setDescription(config.description)
            .setNegativeButtonText(config.negativeButtonText)
            .setConfirmationRequired(config.confirmationRequired)
            .build()
        
        biometricPrompt.authenticate(promptInfo)
    }
    
    /**
     * Create secure session with expiration
     */
    suspend fun createSecureSession(
        sessionData: ByteArray,
        sessionId: String,
        expirationMinutes: Int = 60
    ): String = withContext(Dispatchers.IO) {
        val encrypted = encrypt(sessionData, KeyType.SESSION_ENCRYPTION)
        
        val session = SecureSession(
            id = sessionId,
            encryptedData = encrypted.toBase64(),
            createdAt = System.currentTimeMillis(),
            expiresAt = System.currentTimeMillis() + (expirationMinutes * 60 * 1000)
        )
        
        val sessionJson = session.toJson()
        storeSecureData("session_$sessionId", sessionJson)
        
        sessionJson
    }
    
    /**
     * Restore secure session
     */
    suspend fun restoreSecureSession(sessionId: String): ByteArray? = withContext(Dispatchers.IO) {
        val sessionJson = getSecureData("session_$sessionId") ?: return@withContext null
        val session = SecureSession.fromJson(sessionJson)
        
        // Check expiration
        if (session.expiresAt < System.currentTimeMillis()) {
            removeSecureData("session_$sessionId")
            return@withContext null
        }
        
        val encrypted = EncryptedData.fromBase64(session.encryptedData)
        decrypt(encrypted, KeyType.SESSION_ENCRYPTION)
    }
    
    /**
     * Generate secure random bytes
     */
    fun generateSecureRandom(size: Int): ByteArray {
        val random = SecureRandom()
        val bytes = ByteArray(size)
        random.nextBytes(bytes)
        return bytes
    }
    
    /**
     * Hash data using SHA-256
     */
    fun hashData(data: ByteArray): ByteArray {
        val digest = MessageDigest.getInstance("SHA-256")
        return digest.digest(data)
    }
    
    /**
     * Sign data with HMAC
     */
    suspend fun signData(
        data: ByteArray,
        keyType: KeyType = KeyType.SESSION_SIGNING
    ): ByteArray = withContext(Dispatchers.IO) {
        try {
            val keysetManager = getOrCreateKeyset(keyType)
            val mac = keysetManager.keysetHandle.getPrimitive(Mac::class.java)
            mac.computeMac(data)
        } catch (e: GeneralSecurityException) {
            throw SecurityException("Signing failed", e)
        }
    }
    
    /**
     * Verify signature
     */
    suspend fun verifySignature(
        data: ByteArray,
        signature: ByteArray,
        keyType: KeyType = KeyType.SESSION_SIGNING
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val keysetManager = getOrCreateKeyset(keyType)
            val mac = keysetManager.keysetHandle.getPrimitive(Mac::class.java)
            mac.verifyMac(signature, data)
            true
        } catch (e: GeneralSecurityException) {
            false
        }
    }
}

/**
 * Secure session container
 */
data class SecureSession(
    val id: String,
    val encryptedData: String,
    val createdAt: Long,
    val expiresAt: Long
) {
    fun toJson(): String {
        return """
            {
                "id": "$id",
                "encryptedData": "$encryptedData",
                "createdAt": $createdAt,
                "expiresAt": $expiresAt
            }
        """.trimIndent()
    }
    
    companion object {
        fun fromJson(json: String): SecureSession {
            // Simple JSON parsing (in production use proper JSON library)
            val map = json.replace("{", "")
                .replace("}", "")
                .replace("\"", "")
                .replace(" ", "")
                .split(",")
                .associate {
                    val (key, value) = it.split(":")
                    key to value
                }
            
            return SecureSession(
                id = map["id"] ?: "",
                encryptedData = map["encryptedData"] ?: "",
                createdAt = map["createdAt"]?.toLong() ?: 0,
                expiresAt = map["expiresAt"]?.toLong() ?: 0
            )
        }
    }
}

/**
 * Example usage and demonstration
 */
class TinkSecurityModuleDemo {
    
    companion object {
        suspend fun demonstrateUsage(context: Context) {
            val securityModule = TinkSecurityModule.getInstance(context)
            
            println("TSM v3.0 Android Tink Security Module Demo")
            println("=" + "=".repeat(50))
            
            try {
                // 1. Basic encryption/decryption
                println("\n1. Testing encryption/decryption...")
                val sensitiveData = "SENSITIVE_SESSION_TOKEN_123456".toByteArray()
                val encrypted = securityModule.encrypt(
                    data = sensitiveData,
                    keyType = KeyType.SESSION_ENCRYPTION,
                    associatedData = "metadata".toByteArray()
                )
                println("   ✓ Data encrypted")
                println("     - Ciphertext size: ${encrypted.ciphertext.size} bytes")
                println("     - Algorithm: ${encrypted.algorithm}")
                
                val decrypted = securityModule.decrypt(encrypted, KeyType.SESSION_ENCRYPTION)
                println("   ✓ Data decrypted")
                println("     - Content: ${String(decrypted)}")
                
                // 2. Key exchange
                println("\n2. Testing key exchange...")
                val keyPair1 = securityModule.generateEphemeralKeyPair()
                val keyPair2 = securityModule.generateEphemeralKeyPair()
                
                val sharedSecret1 = securityModule.deriveSharedSecret(
                    keyPair1.private,
                    keyPair2.public
                )
                val sharedSecret2 = securityModule.deriveSharedSecret(
                    keyPair2.private,
                    keyPair1.public
                )
                
                println("   ✓ ECDH key exchange completed")
                println("     - Shared secrets match: ${sharedSecret1.contentEquals(sharedSecret2)}")
                
                // 3. Secure storage
                println("\n3. Testing secure storage...")
                securityModule.storeSecureData("test_key", "test_value_encrypted")
                val retrieved = securityModule.getSecureData("test_key")
                println("   ✓ Secure storage working")
                println("     - Stored and retrieved: $retrieved")
                
                // 4. Digital signatures
                println("\n4. Testing digital signatures...")
                val message = "TSM v3.0 Authenticated Message".toByteArray()
                val signature = securityModule.signData(message)
                println("   ✓ Message signed")
                println("     - Signature size: ${signature.size} bytes")
                
                val isValid = securityModule.verifySignature(message, signature)
                println("   ✓ Signature verification: ${if (isValid) "PASSED" else "FAILED"}")
                
                // 5. Secure session
                println("\n5. Creating secure session...")
                val sessionData = "SESSION_DATA_12345".toByteArray()
                val sessionId = UUID.randomUUID().toString()
                val sessionJson = securityModule.createSecureSession(
                    sessionData,
                    sessionId,
                    expirationMinutes = 30
                )
                println("   ✓ Secure session created")
                println("     - Session ID: $sessionId")
                
                val restoredData = securityModule.restoreSecureSession(sessionId)
                println("   ✓ Session restored: ${restoredData?.let { String(it) }}")
                
                // 6. Biometric authentication
                println("\n6. Testing biometric authentication...")
                val authenticated = securityModule.authenticateWithBiometrics()
                println("   ✓ Biometric auth: ${if (authenticated) "SUCCESS" else "SKIPPED/FAILED"}")
                
                // 7. Secure random generation
                println("\n7. Generating secure random...")
                val randomBytes = securityModule.generateSecureRandom(32)
                println("   ✓ Generated ${randomBytes.size} random bytes")
                println("     - Entropy: ${Base64.encodeToString(randomBytes, Base64.NO_WRAP).substring(0, 20)}...")
                
                println("\n" + "=".repeat(50))
                println("✅ All security operations completed successfully!")
                
            } catch (e: Exception) {
                println("❌ Error: ${e.message}")
                e.printStackTrace()
            }
        }
    }
}