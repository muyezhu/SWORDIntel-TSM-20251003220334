package com.tsm.mobile.security

import android.content.Context
import android.util.Base64
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKeys
import com.google.crypto.tink.Aead
import com.google.crypto.tink.KeysetHandle
import com.google.crypto.tink.aead.AeadConfig
import com.google.crypto.tink.integration.android.AndroidKeysetManager

/**
 * Helper responsible for bootstrapping Google Tink and providing symmetric
 * encryption utilities for the Android client.
 */
object TinkCryptoModule {
    private const val KEYSET_NAME = "tsm_aead_keyset"
    private const val PREF_FILE_NAME = "tsm_secure_prefs"
    @Volatile
    private var aead: Aead? = null

    /** Initialise the Tink runtime and key material. */
    @Synchronized
    fun initialise(context: Context) {
        if (aead != null) return

        AeadConfig.register()

        val masterKeyAlias = MasterKeys.getOrCreate(MasterKeys.AES256_GCM_SPEC)

        val keysetHandle: KeysetHandle = AndroidKeysetManager.Builder()
            .withSharedPref(context, KEYSET_NAME, PREF_FILE_NAME)
            .withKeyTemplate(com.google.crypto.tink.aead.AeadKeyTemplates.AES256_GCM)
            .withMasterKeyUri("android-keystore://$masterKeyAlias")
            .build()
            .keysetHandle

        aead = keysetHandle.getPrimitive(Aead::class.java)
    }

    /** Encrypt arbitrary data with associated data (optional). */
    fun encrypt(plaintext: ByteArray, associatedData: ByteArray? = null): ByteArray {
        val primitive = aead ?: throw IllegalStateException("TinkCryptoModule not initialised")
        return primitive.encrypt(plaintext, associatedData)
    }

    /** Decrypt ciphertext previously produced by [encrypt]. */
    fun decrypt(ciphertext: ByteArray, associatedData: ByteArray? = null): ByteArray {
        val primitive = aead ?: throw IllegalStateException("TinkCryptoModule not initialised")
        return primitive.decrypt(ciphertext, associatedData)
    }

    /** Convenience accessor for encrypted shared preferences. */
    fun encryptedPreferences(context: Context, fileName: String = "tsm_preferences"): SharedPreferences {
        val masterKeyAlias = MasterKeys.getOrCreate(MasterKeys.AES256_GCM_SPEC)
        return EncryptedSharedPreferences.create(
            fileName,
            masterKeyAlias,
            context,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
        )
    }

    /** Persist an arbitrary string inside encrypted SharedPreferences. */
    fun putSecureString(context: Context, key: String, value: String) {
        val prefs = encryptedPreferences(context)
        prefs.edit().putString(key, value).apply()
    }

    /** Retrieve an arbitrary string from encrypted SharedPreferences. */
    fun getSecureString(context: Context, key: String): String? {
        val prefs = encryptedPreferences(context)
        return prefs.getString(key, null)
    }

    /** Encode ciphertext to a base64 string for transport. */
    fun encryptToBase64(data: ByteArray, associatedData: ByteArray? = null): String {
        val cipher = encrypt(data, associatedData)
        return Base64.encodeToString(cipher, Base64.NO_WRAP)
    }

    /** Decode base64 ciphertext and decrypt. */
    fun decryptFromBase64(data: String, associatedData: ByteArray? = null): ByteArray {
        val decoded = Base64.decode(data, Base64.NO_WRAP)
        return decrypt(decoded, associatedData)
    }
}
