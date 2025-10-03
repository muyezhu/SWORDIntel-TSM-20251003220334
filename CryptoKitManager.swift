//
//  CryptoKitManager.swift
//  TSM v3.0+ iOS Security Component
//
//  Handles all cryptographic operations for the mobile app using CryptoKit
//  GHOST Protocol: PHANTOM
//  Priority: HIGH
//

import Foundation
import CryptoKit
import Security
import LocalAuthentication

/// Errors that can occur during cryptographic operations
enum CryptoKitManagerError: Error {
    case keyGenerationFailed
    case keychainAccessFailed(OSStatus)
    case encryptionFailed
    case decryptionFailed
    case authenticationFailed
    case invalidInput
    case keyNotFound
    case biometricAuthenticationFailed
    case unsupportedOperation
}

/// Key types supported by the manager
enum KeyType: String, CaseIterable {
    case sessionEncryption = "com.tsm.key.session.encryption"
    case sessionSigning = "com.tsm.key.session.signing"
    case masterKey = "com.tsm.key.master"
    case backupKey = "com.tsm.key.backup"
    case p2pKey = "com.tsm.key.p2p"
}

/// Encryption schemes available
enum EncryptionScheme {
    case chaCha20Poly1305
    case aesgcm256
    case xchacha20poly1305  // Extended nonce variant
}

/// Biometric authentication options
struct BiometricOptions {
    var requireAuthentication: Bool = true
    var authenticationReason: String = "Authenticate to access TSM secure data"
    var fallbackToPasscode: Bool = true
    var invalidateOnBiometricChange: Bool = true
}

/// Container for encrypted data with metadata
struct EncryptedData: Codable {
    let ciphertext: Data
    let nonce: Data
    let tag: Data?
    let algorithm: String
    let timestamp: Date
    let keyId: String?
    
    var combined: Data {
        var result = Data()
        result.append(nonce)
        result.append(ciphertext)
        if let tag = tag {
            result.append(tag)
        }
        return result
    }
}

/// Main cryptographic operations manager for iOS
class CryptoKitManager {
    
    // MARK: - Properties
    
    static let shared = CryptoKitManager()
    
    private let keychainService = "com.tsm.cryptokit"
    private let keychainAccessGroup: String? = nil  // Set to share across app extensions
    
    private var cachedKeys: [KeyType: SymmetricKey] = [:]
    private let keysCacheLock = NSLock()
    
    private let context = LAContext()
    
    // MARK: - Initialization
    
    private init() {
        // Configure biometric authentication context
        context.touchIDAuthenticationAllowableReuseDuration = 10.0
    }
    
    // MARK: - Key Generation
    
    /// Generate a new symmetric key for encryption
    /// - Parameters:
    ///   - type: The type/purpose of the key
    ///   - bits: Key size in bits (256 by default)
    /// - Returns: The generated symmetric key
    func generateKey(for type: KeyType, bits: Int = 256) throws -> SymmetricKey {
        let key = SymmetricKey(size: SymmetricKeySize(bitCount: bits)!)
        
        // Store in keychain
        try storeKey(key, for: type)
        
        // Cache the key
        keysCacheLock.lock()
        cachedKeys[type] = key
        keysCacheLock.unlock()
        
        return key
    }
    
    /// Generate an ephemeral key pair for key exchange
    /// - Returns: Tuple of private and public keys
    func generateEphemeralKeyPair() -> (privateKey: P256.KeyAgreement.PrivateKey, 
                                        publicKey: P256.KeyAgreement.PublicKey) {
        let privateKey = P256.KeyAgreement.PrivateKey()
        return (privateKey, privateKey.publicKey)
    }
    
    /// Derive a shared secret using ECDH
    /// - Parameters:
    ///   - privateKey: Our private key
    ///   - publicKey: Peer's public key
    ///   - salt: Optional salt for key derivation
    /// - Returns: Derived symmetric key
    func deriveSharedSecret(privateKey: P256.KeyAgreement.PrivateKey,
                          publicKey: P256.KeyAgreement.PublicKey,
                          salt: Data = Data()) throws -> SymmetricKey {
        let sharedSecret = try privateKey.sharedSecretFromKeyAgreement(with: publicKey)
        
        // Derive symmetric key using HKDF
        let symmetricKey = sharedSecret.hkdfDerivedSymmetricKey(
            using: SHA256.self,
            salt: salt,
            sharedInfo: Data("TSM-iOS-SharedKey".utf8),
            outputByteCount: 32
        )
        
        return symmetricKey
    }
    
    // MARK: - Encryption/Decryption
    
    /// Encrypt data using ChaCha20-Poly1305
    /// - Parameters:
    ///   - data: Data to encrypt
    ///   - keyType: Key type to use for encryption
    ///   - additionalData: Optional authenticated additional data
    /// - Returns: Encrypted data container
    func encrypt(_ data: Data, 
                with keyType: KeyType,
                additionalData: Data? = nil) throws -> EncryptedData {
        
        let key = try retrieveKey(for: keyType)
        
        // Generate nonce (96 bits for ChaCha20-Poly1305)
        let nonce = ChaChaPoly.Nonce()
        
        // Create sealed box
        let sealedBox = try ChaChaPoly.seal(
            data,
            using: key,
            nonce: nonce,
            authenticating: additionalData ?? Data()
        )
        
        return EncryptedData(
            ciphertext: sealedBox.ciphertext,
            nonce: nonce.withUnsafeBytes { Data($0) },
            tag: sealedBox.tag,
            algorithm: "ChaCha20-Poly1305",
            timestamp: Date(),
            keyId: keyType.rawValue
        )
    }
    
    /// Decrypt data using ChaCha20-Poly1305
    /// - Parameters:
    ///   - encryptedData: Encrypted data container
    ///   - keyType: Key type to use for decryption
    ///   - additionalData: Optional authenticated additional data
    /// - Returns: Decrypted data
    func decrypt(_ encryptedData: EncryptedData,
                with keyType: KeyType,
                additionalData: Data? = nil) throws -> Data {
        
        let key = try retrieveKey(for: keyType)
        
        // Reconstruct nonce
        guard let nonce = try? ChaChaPoly.Nonce(data: encryptedData.nonce) else {
            throw CryptoKitManagerError.decryptionFailed
        }
        
        // Create sealed box from components
        let sealedBox = try ChaChaPoly.SealedBox(
            nonce: nonce,
            ciphertext: encryptedData.ciphertext,
            tag: encryptedData.tag ?? Data()
        )
        
        // Decrypt
        let decryptedData = try ChaChaPoly.open(
            sealedBox,
            using: key,
            authenticating: additionalData ?? Data()
        )
        
        return decryptedData
    }
    
    /// Encrypt data using AES-GCM
    /// - Parameters:
    ///   - data: Data to encrypt
    ///   - key: Symmetric key
    /// - Returns: Combined nonce + ciphertext + tag
    func encryptAESGCM(_ data: Data, with key: SymmetricKey) throws -> Data {
        let sealedBox = try AES.GCM.seal(data, using: key)
        return sealedBox.combined ?? Data()
    }
    
    /// Decrypt data using AES-GCM
    /// - Parameters:
    ///   - sealedData: Combined nonce + ciphertext + tag
    ///   - key: Symmetric key
    /// - Returns: Decrypted data
    func decryptAESGCM(_ sealedData: Data, with key: SymmetricKey) throws -> Data {
        let sealedBox = try AES.GCM.SealedBox(combined: sealedData)
        return try AES.GCM.open(sealedBox, using: key)
    }
    
    // MARK: - Digital Signatures
    
    /// Generate a signing key pair
    /// - Returns: Tuple of private and public keys
    func generateSigningKeyPair() -> (privateKey: P256.Signing.PrivateKey,
                                     publicKey: P256.Signing.PublicKey) {
        let privateKey = P256.Signing.PrivateKey()
        return (privateKey, privateKey.publicKey)
    }
    
    /// Sign data using ECDSA
    /// - Parameters:
    ///   - data: Data to sign
    ///   - privateKey: Private signing key
    /// - Returns: Digital signature
    func sign(_ data: Data, with privateKey: P256.Signing.PrivateKey) throws -> Data {
        let signature = try privateKey.signature(for: data)
        return signature.rawRepresentation
    }
    
    /// Verify a digital signature
    /// - Parameters:
    ///   - signature: Digital signature
    ///   - data: Original data
    ///   - publicKey: Public key for verification
    /// - Returns: True if signature is valid
    func verify(signature: Data, 
               for data: Data,
               with publicKey: P256.Signing.PublicKey) -> Bool {
        guard let sig = try? P256.Signing.ECDSASignature(rawRepresentation: signature) else {
            return false
        }
        return publicKey.isValidSignature(sig, for: data)
    }
    
    // MARK: - Keychain Operations
    
    /// Store a symmetric key in the Keychain
    /// - Parameters:
    ///   - key: Key to store
    ///   - type: Key type identifier
    ///   - biometric: Whether to require biometric authentication
    private func storeKey(_ key: SymmetricKey,
                         for type: KeyType,
                         requireBiometric: Bool = true) throws {
        
        let keyData = key.withUnsafeBytes { Data($0) }
        
        var query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: keychainService,
            kSecAttrAccount as String: type.rawValue,
            kSecValueData as String: keyData,
            kSecAttrAccessible as String: kSecAttrAccessibleWhenUnlockedThisDeviceOnly
        ]
        
        // Add biometric protection if required
        if requireBiometric && context.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: nil) {
            let access = SecAccessControlCreateWithFlags(
                nil,
                kSecAttrAccessibleWhenUnlockedThisDeviceOnly,
                [.biometryCurrentSet, .privateKeyUsage],
                nil
            )
            query[kSecAttrAccessControl as String] = access
        }
        
        // Delete existing key if present
        SecItemDelete(query as CFDictionary)
        
        // Add new key
        let status = SecItemAdd(query as CFDictionary, nil)
        
        guard status == errSecSuccess else {
            throw CryptoKitManagerError.keychainAccessFailed(status)
        }
    }
    
    /// Retrieve a symmetric key from the Keychain
    /// - Parameter type: Key type identifier
    /// - Returns: The retrieved symmetric key
    private func retrieveKey(for type: KeyType) throws -> SymmetricKey {
        // Check cache first
        keysCacheLock.lock()
        if let cachedKey = cachedKeys[type] {
            keysCacheLock.unlock()
            return cachedKey
        }
        keysCacheLock.unlock()
        
        // Query keychain
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: keychainService,
            kSecAttrAccount as String: type.rawValue,
            kSecReturnData as String: true,
            kSecMatchLimit as String: kSecMatchLimitOne,
            kSecUseAuthenticationContext as String: context
        ]
        
        var result: AnyObject?
        let status = SecItemCopyMatching(query as CFDictionary, &result)
        
        guard status == errSecSuccess,
              let keyData = result as? Data else {
            if status == errSecItemNotFound {
                throw CryptoKitManagerError.keyNotFound
            } else {
                throw CryptoKitManagerError.keychainAccessFailed(status)
            }
        }
        
        let key = SymmetricKey(data: keyData)
        
        // Cache the key
        keysCacheLock.lock()
        cachedKeys[type] = key
        keysCacheLock.unlock()
        
        return key
    }
    
    /// Delete a key from the Keychain
    /// - Parameter type: Key type to delete
    func deleteKey(for type: KeyType) throws {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: keychainService,
            kSecAttrAccount as String: type.rawValue
        ]
        
        let status = SecItemDelete(query as CFDictionary)
        
        guard status == errSecSuccess || status == errSecItemNotFound else {
            throw CryptoKitManagerError.keychainAccessFailed(status)
        }
        
        // Remove from cache
        keysCacheLock.lock()
        cachedKeys.removeValue(forKey: type)
        keysCacheLock.unlock()
    }
    
    /// Delete all keys from Keychain (emergency wipe)
    func wipeAllKeys() throws {
        // Delete each key type
        for keyType in KeyType.allCases {
            try? deleteKey(for: keyType)
        }
        
        // Clear cache
        keysCacheLock.lock()
        cachedKeys.removeAll()
        keysCacheLock.unlock()
        
        // Delete all items for this service
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: keychainService
        ]
        SecItemDelete(query as CFDictionary)
    }
    
    // MARK: - Biometric Authentication
    
    /// Authenticate user with biometrics
    /// - Parameter reason: Reason for authentication
    /// - Returns: Success status
    func authenticateWithBiometrics(reason: String = "Authenticate to access secure data") async -> Bool {
        let context = LAContext()
        var error: NSError?
        
        guard context.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: &error) else {
            return false
        }
        
        do {
            let success = try await context.evaluatePolicy(
                .deviceOwnerAuthenticationWithBiometrics,
                localizedReason: reason
            )
            return success
        } catch {
            return false
        }
    }
    
    // MARK: - Secure Random Generation
    
    /// Generate cryptographically secure random data
    /// - Parameter count: Number of bytes to generate
    /// - Returns: Random data
    func generateSecureRandom(count: Int) -> Data {
        var bytes = [UInt8](repeating: 0, count: count)
        let status = SecRandomCopyBytes(kSecRandomDefault, count, &bytes)
        
        guard status == errSecSuccess else {
            // Fallback to CryptoKit random
            return SymmetricKey(size: SymmetricKeySize(bitCount: count * 8)!)
                .withUnsafeBytes { Data($0) }
        }
        
        return Data(bytes)
    }
    
    // MARK: - Password Hashing
    
    /// Hash a password using Argon2id (simulated with PBKDF2)
    /// - Parameters:
    ///   - password: Password to hash
    ///   - salt: Salt for hashing
    ///   - iterations: Number of iterations
    /// - Returns: Hashed password
    func hashPassword(_ password: String,
                     salt: Data? = nil,
                     iterations: Int = 100_000) -> Data {
        let passwordData = Data(password.utf8)
        let salt = salt ?? generateSecureRandom(count: 16)
        
        // Using PBKDF2 as Argon2 is not available in CryptoKit
        let derivedKey = PBKDF2<SHA256>.deriveKey(
            fromPassword: passwordData,
            salt: salt,
            outputByteCount: 32,
            rounds: iterations
        )
        
        return derivedKey
    }
    
    // MARK: - Session Management
    
    /// Create a secure session with encrypted storage
    /// - Parameters:
    ///   - sessionData: Session data to encrypt
    ///   - identifier: Session identifier
    /// - Returns: Encrypted session container
    func createSecureSession(data sessionData: Data,
                           identifier: String) throws -> Data {
        // Generate session key if not exists
        let sessionKey: SymmetricKey
        do {
            sessionKey = try retrieveKey(for: .sessionEncryption)
        } catch CryptoKitManagerError.keyNotFound {
            sessionKey = try generateKey(for: .sessionEncryption)
        }
        
        // Encrypt session data
        let encrypted = try encrypt(sessionData, with: .sessionEncryption)
        
        // Create session container
        let container = SessionContainer(
            id: identifier,
            encryptedData: encrypted,
            createdAt: Date(),
            expiresAt: Date().addingTimeInterval(86400) // 24 hours
        )
        
        return try JSONEncoder().encode(container)
    }
    
    /// Restore a secure session
    /// - Parameter containerData: Encrypted session container
    /// - Returns: Decrypted session data
    func restoreSecureSession(from containerData: Data) throws -> Data {
        let container = try JSONDecoder().decode(SessionContainer.self, from: containerData)
        
        // Check expiration
        guard container.expiresAt > Date() else {
            throw CryptoKitManagerError.authenticationFailed
        }
        
        // Decrypt session data
        return try decrypt(container.encryptedData, with: .sessionEncryption)
    }
}

// MARK: - Supporting Types

/// Container for encrypted session data
struct SessionContainer: Codable {
    let id: String
    let encryptedData: EncryptedData
    let createdAt: Date
    let expiresAt: Date
}

// MARK: - PBKDF2 Extension

extension PBKDF2 {
    static func deriveKey(fromPassword password: Data,
                         salt: Data,
                         outputByteCount: Int,
                         rounds: Int) -> Data {
        var derivedKey = Data(count: outputByteCount)
        
        derivedKey.withUnsafeMutableBytes { derivedKeyBytes in
            password.withUnsafeBytes { passwordBytes in
                salt.withUnsafeBytes { saltBytes in
                    CCKeyDerivationPBKDF(
                        CCPBKDFAlgorithm(kCCPBKDF2),
                        passwordBytes.baseAddress?.assumingMemoryBound(to: Int8.self),
                        passwordBytes.count,
                        saltBytes.baseAddress?.assumingMemoryBound(to: UInt8.self),
                        saltBytes.count,
                        CCPseudoRandomAlgorithm(kCCPRFHmacAlgSHA256),
                        UInt32(rounds),
                        derivedKeyBytes.baseAddress?.assumingMemoryBound(to: UInt8.self),
                        outputByteCount
                    )
                }
            }
        }
        
        return derivedKey
    }
}

// Import CommonCrypto for PBKDF2
import CommonCrypto

// MARK: - Example Usage

class CryptoKitManagerExample {
    
    static func demonstrateUsage() async {
        let manager = CryptoKitManager.shared
        
        do {
            print("TSM v3.0 iOS CryptoKit Manager Demo")
            print("=" + String(repeating: "=", count: 50))
            
            // 1. Generate and store master key
            print("\n1. Generating master key...")
            let masterKey = try manager.generateKey(for: .masterKey)
            print("   ✓ Master key generated and stored in Keychain")
            
            // 2. Encrypt sensitive data
            print("\n2. Encrypting session data...")
            let sessionData = "SENSITIVE_SESSION_TOKEN_123456".data(using: .utf8)!
            let encrypted = try manager.encrypt(sessionData, with: .masterKey)
            print("   ✓ Data encrypted with ChaCha20-Poly1305")
            print("     - Ciphertext: \(encrypted.ciphertext.count) bytes")
            print("     - Nonce: \(encrypted.nonce.count) bytes")
            
            // 3. Decrypt data
            print("\n3. Decrypting session data...")
            let decrypted = try manager.decrypt(encrypted, with: .masterKey)
            let decryptedString = String(data: decrypted, encoding: .utf8)!
            print("   ✓ Data decrypted successfully")
            print("     - Content: \(decryptedString)")
            
            // 4. Key exchange
            print("\n4. Performing key exchange...")
            let (privateKey, publicKey) = manager.generateEphemeralKeyPair()
            let (peerPrivateKey, peerPublicKey) = manager.generateEphemeralKeyPair()
            
            let sharedSecret1 = try manager.deriveSharedSecret(
                privateKey: privateKey,
                publicKey: peerPublicKey
            )
            let sharedSecret2 = try manager.deriveSharedSecret(
                privateKey: peerPrivateKey,
                publicKey: publicKey
            )
            print("   ✓ ECDH key exchange completed")
            print("     - Shared secrets match: \(sharedSecret1 == sharedSecret2)")
            
            // 5. Digital signatures
            print("\n5. Creating digital signature...")
            let (signingKey, verifyingKey) = manager.generateSigningKeyPair()
            let message = "TSM v3.0 Authenticated Message".data(using: .utf8)!
            let signature = try manager.sign(message, with: signingKey)
            print("   ✓ Message signed with ECDSA")
            
            let isValid = manager.verify(
                signature: signature,
                for: message,
                with: verifyingKey
            )
            print("   ✓ Signature verification: \(isValid ? "PASSED" : "FAILED")")
            
            // 6. Biometric authentication
            print("\n6. Testing biometric authentication...")
            let authenticated = await manager.authenticateWithBiometrics(
                reason: "Access TSM secure session"
            )
            print("   ✓ Biometric auth: \(authenticated ? "SUCCESS" : "SKIPPED (simulator)")")
            
            // 7. Secure session
            print("\n7. Creating secure session...")
            let sessionContainer = try manager.createSecureSession(
                data: sessionData,
                identifier: UUID().uuidString
            )
            print("   ✓ Secure session created: \(sessionContainer.count) bytes")
            
            let restoredData = try manager.restoreSecureSession(from: sessionContainer)
            print("   ✓ Session restored successfully")
            
            print("\n" + String(repeating: "=", count: 50))
            print("✅ All cryptographic operations completed successfully!")
            
        } catch {
            print("❌ Error: \(error)")
        }
    }
}