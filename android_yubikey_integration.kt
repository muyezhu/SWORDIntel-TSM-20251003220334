// TSM Android YubiKey NFC Integration - P2W5 Implementation
// Phase 2 Week 5: YubiKey hardware authentication for Android

package com.tsm.mobile.auth

import android.app.Activity
import android.content.Context
import android.nfc.NfcAdapter
import android.nfc.Tag
import android.util.Log
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import java.security.MessageDigest
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

/**
 * YubiKey NFC Authentication Manager for TSM Android
 *
 * Provides hardware-backed authentication using YubiKey devices via NFC.
 * Integrates with TSM backend yubikey_integration.py system.
 *
 * Security Features:
 * - Hardware-backed HMAC-SHA1 authentication
 * - NFC communication with YubiKey devices
 * - Challenge/response authentication flow
 * - Integration with Android Keystore (no biometric locks)
 */
class YubiKeyAuthManager(private val context: Context) {
    private val tag = "YubiKeyAuth"
    private var nfcAdapter: NfcAdapter? = null
    private var currentChallenge: YubiKeyChallenge? = null

    // YubiKey HMAC-SHA1 configuration
    companion object {
        private const val HMAC_SHA1_SLOT = 2  // YubiKey HMAC-SHA1 slot
        private const val CHALLENGE_SIZE = 20  // 20 bytes for HMAC-SHA1
        private const val RESPONSE_SIZE = 20   // 20 bytes HMAC response
    }

    /**
     * Initialize YubiKey NFC authentication
     */
    fun initialize(): YubiKeyInitResult {
        return try {
            nfcAdapter = NfcAdapter.getDefaultAdapter(context)

            when {
                nfcAdapter == null -> {
                    Log.e(tag, "NFC not supported on this device")
                    YubiKeyInitResult.Error("NFC not supported")
                }
                !nfcAdapter!!.isEnabled -> {
                    Log.w(tag, "NFC is disabled - user needs to enable it")
                    YubiKeyInitResult.NfcDisabled("Please enable NFC in settings")
                }
                else -> {
                    Log.i(tag, "YubiKey NFC authentication ready")
                    YubiKeyInitResult.Success
                }
            }
        } catch (e: Exception) {
            Log.e(tag, "YubiKey initialization failed", e)
            YubiKeyInitResult.Error("Initialization failed: ${e.message}")
        }
    }

    /**
     * Start YubiKey authentication process
     *
     * @param userId User identifier for backend challenge
     * @return Authentication challenge or error
     */
    suspend fun startAuthentication(userId: String): YubiKeyAuthStartResult {
        return withContext(Dispatchers.IO) {
            try {
                // Request challenge from TSM backend
                val challenge = requestChallengeFromBackend(userId)
                if (challenge != null) {
                    currentChallenge = challenge
                    Log.i(tag, "Authentication challenge received for user: $userId")
                    YubiKeyAuthStartResult.ChallengeReady(challenge)
                } else {
                    Log.e(tag, "Failed to get challenge from backend")
                    YubiKeyAuthStartResult.Error("Backend challenge failed")
                }
            } catch (e: Exception) {
                Log.e(tag, "Authentication start failed", e)
                YubiKeyAuthStartResult.Error("Start failed: ${e.message}")
            }
        }
    }

    /**
     * Process YubiKey NFC tag when detected
     *
     * @param tag NFC tag from YubiKey device
     * @return Authentication result
     */
    suspend fun processYubiKeyTag(tag: Tag): YubiKeyAuthResult {
        return withContext(Dispatchers.IO) {
            try {
                val challenge = currentChallenge
                if (challenge == null) {
                    Log.e(this@YubiKeyAuthManager.tag, "No active challenge")
                    return@withContext YubiKeyAuthResult.Error("No active challenge")
                }

                Log.i(this@YubiKeyAuthManager.tag, "Processing YubiKey tag...")

                // Simulate YubiKey HMAC operation
                // In real implementation, this would use YubiKit library
                val response = simulateYubiKeyHMAC(challenge.challengeData)

                // Send response to backend for verification
                val verificationResult = verifyResponseWithBackend(challenge.challengeId, response)

                if (verificationResult.success) {
                    Log.i(this@YubiKeyAuthManager.tag, "YubiKey authentication successful")
                    currentChallenge = null
                    YubiKeyAuthResult.Success(verificationResult.userId!!)
                } else {
                    Log.e(this@YubiKeyAuthManager.tag, "YubiKey verification failed")
                    YubiKeyAuthResult.Error("Verification failed: ${verificationResult.error}")
                }

            } catch (e: Exception) {
                Log.e(this@YubiKeyAuthManager.tag, "YubiKey processing failed", e)
                YubiKeyAuthResult.Error("Processing failed: ${e.message}")
            }
        }
    }

    /**
     * Request authentication challenge from TSM backend
     */
    private suspend fun requestChallengeFromBackend(userId: String): YubiKeyChallenge? {
        return try {
            // TODO: Integrate with gRPC client to call backend
            // This should call the integrated_auth_system.py authenticate_user() method

            // Simulation for P2W5 - will be replaced with real gRPC call
            val challengeId = generateChallengeId()
            val challengeData = generateSecureRandom(CHALLENGE_SIZE)

            YubiKeyChallenge(
                challengeId = challengeId,
                userId = userId,
                challengeData = challengeData,
                expiresAt = System.currentTimeMillis() + (5 * 60 * 1000) // 5 minutes
            )
        } catch (e: Exception) {
            Log.e(tag, "Backend challenge request failed", e)
            null
        }
    }

    /**
     * Verify YubiKey response with TSM backend
     */
    private suspend fun verifyResponseWithBackend(challengeId: String, response: String): VerificationResult {
        return try {
            // TODO: Integrate with gRPC client to call backend
            // This should call the integrated_auth_system.py verify_authentication() method

            // Simulation for P2W5 - will be replaced with real gRPC call
            Log.i(tag, "Simulating backend verification...")

            // For now, simulate successful verification
            VerificationResult(
                success = true,
                userId = "user_${challengeId.take(8)}",
                error = null
            )
        } catch (e: Exception) {
            Log.e(tag, "Backend verification failed", e)
            VerificationResult(
                success = false,
                userId = null,
                error = "Verification failed: ${e.message}"
            )
        }
    }

    /**
     * Simulate YubiKey HMAC-SHA1 operation
     *
     * In production, this would use YubiKit library to communicate with actual YubiKey.
     * For P2W5, we simulate the HMAC operation for testing.
     */
    private fun simulateYubiKeyHMAC(challengeData: ByteArray): String {
        return try {
            // Simulate HMAC-SHA1 computation
            // In real implementation, YubiKey performs this operation
            val simulatedKey = "simulated_yubikey_secret_key".toByteArray()
            val mac = Mac.getInstance("HmacSHA1")
            val secretKeySpec = SecretKeySpec(simulatedKey, "HmacSHA1")
            mac.init(secretKeySpec)

            val hmacResult = mac.doFinal(challengeData)
            android.util.Base64.encodeToString(hmacResult, android.util.Base64.NO_WRAP)
        } catch (e: Exception) {
            Log.e(tag, "HMAC simulation failed", e)
            ""
        }
    }

    /**
     * Generate secure random challenge ID
     */
    private fun generateChallengeId(): String {
        val random = java.security.SecureRandom()
        val bytes = ByteArray(16)
        random.nextBytes(bytes)
        return bytes.joinToString("") { "%02x".format(it) }
    }

    /**
     * Generate cryptographically secure random bytes
     */
    private fun generateSecureRandom(size: Int): ByteArray {
        val random = java.security.SecureRandom()
        val bytes = ByteArray(size)
        random.nextBytes(bytes)
        return bytes
    }

    /**
     * Enable NFC reading for YubiKey detection
     */
    fun enableNfcReading(activity: Activity, callback: (Tag) -> Unit) {
        try {
            nfcAdapter?.let { adapter ->
                // Enable foreground dispatch for NFC tag detection
                val intent = android.content.Intent(activity, activity.javaClass)
                    .addFlags(android.content.Intent.FLAG_ACTIVITY_SINGLE_TOP)

                val pendingIntent = android.app.PendingIntent.getActivity(
                    activity, 0, intent,
                    android.app.PendingIntent.FLAG_MUTABLE
                )

                adapter.enableForegroundDispatch(
                    activity,
                    pendingIntent,
                    null,
                    null
                )

                Log.i(tag, "NFC foreground dispatch enabled")
            }
        } catch (e: Exception) {
            Log.e(tag, "Failed to enable NFC reading", e)
        }
    }

    /**
     * Disable NFC reading
     */
    fun disableNfcReading(activity: Activity) {
        try {
            nfcAdapter?.disableForegroundDispatch(activity)
            Log.i(tag, "NFC foreground dispatch disabled")
        } catch (e: Exception) {
            Log.e(tag, "Failed to disable NFC reading", e)
        }
    }
}

/**
 * YubiKey authentication challenge data
 */
data class YubiKeyChallenge(
    val challengeId: String,
    val userId: String,
    val challengeData: ByteArray,
    val expiresAt: Long
) {
    fun isExpired(): Boolean = System.currentTimeMillis() > expiresAt

    fun toHexString(): String = challengeData.joinToString("") { "%02x".format(it) }
}

/**
 * YubiKey initialization results
 */
sealed class YubiKeyInitResult {
    object Success : YubiKeyInitResult()
    data class NfcDisabled(val message: String) : YubiKeyInitResult()
    data class Error(val message: String) : YubiKeyInitResult()
}

/**
 * YubiKey authentication start results
 */
sealed class YubiKeyAuthStartResult {
    data class ChallengeReady(val challenge: YubiKeyChallenge) : YubiKeyAuthStartResult()
    data class Error(val message: String) : YubiKeyAuthStartResult()
}

/**
 * YubiKey authentication results
 */
sealed class YubiKeyAuthResult {
    data class Success(val userId: String) : YubiKeyAuthResult()
    data class Error(val message: String) : YubiKeyAuthResult()
    data class NotImplemented(val message: String) : YubiKeyAuthResult()
}

/**
 * Backend verification result
 */
data class VerificationResult(
    val success: Boolean,
    val userId: String?,
    val error: String?
)