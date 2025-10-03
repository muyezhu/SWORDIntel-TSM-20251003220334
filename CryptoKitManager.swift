import Foundation
import CryptoKit
import Security

/// `CryptoKitManager` centralises all cryptographic operations performed by the
/// mobile client. Keys are persisted in the Secure Enclave backed keychain
/// whenever possible.
final class CryptoKitManager {
    static let shared = CryptoKitManager()

    private let symmetricKeyTag = "com.tsm.mobile.symmetrickey"

    private init() {}

    /// Generates or retrieves a symmetric key stored in the keychain.
    /// - Returns: `SymmetricKey` for ChaChaPoly operations.
    /// - Throws: ``CryptoError.keychainFailure`` when the key cannot be stored or retrieved.
    func symmetricKey() throws -> SymmetricKey {
        if let existing = try loadKey() {
            return existing
        }

        let key = SymmetricKey(size: .bits256)
        try storeKey(key)
        return key
    }

    /// Encrypts data using ChaCha20-Poly1305 and returns the combined cipher text bundle.
    func encrypt(_ data: Data, contextInfo: Data? = nil) throws -> Data {
        let key = try symmetricKey()
        let sealed = try ChaChaPoly.seal(data, using: key, authenticating: contextInfo ?? Data())
        return sealed.combined
    }

    /// Decrypts a ChaCha20-Poly1305 combined cipher text bundle.
    func decrypt(_ combined: Data, contextInfo: Data? = nil) throws -> Data {
        let key = try symmetricKey()
        let sealedBox = try ChaChaPoly.SealedBox(combined: combined)
        return try ChaChaPoly.open(sealedBox, using: key, authenticating: contextInfo ?? Data())
    }

    // MARK: - Keychain helpers

    private func loadKey() throws -> SymmetricKey? {
        let query: [CFString: Any] = [
            kSecClass: kSecClassKey,
            kSecAttrApplicationTag: symmetricKeyTag.data(using: .utf8)!,
            kSecAttrKeyType: kSecAttrKeyTypeAES,
            kSecReturnData: true,
            kSecMatchLimit: kSecMatchLimitOne,
        ]

        var item: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &item)

        if status == errSecSuccess {
            guard let data = item as? Data else { return nil }
            return SymmetricKey(data: data)
        }

        if status == errSecItemNotFound {
            return nil
        }

        throw CryptoError.keychainFailure(status)
    }

    private func storeKey(_ key: SymmetricKey) throws {
        let query: [CFString: Any] = [
            kSecClass: kSecClassKey,
            kSecAttrApplicationTag: symmetricKeyTag.data(using: .utf8)!,
            kSecAttrKeyType: kSecAttrKeyTypeAES,
            kSecAttrAccessible: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly,
            kSecValueData: key.withUnsafeBytes { Data($0) },
        ]

        let status = SecItemAdd(query as CFDictionary, nil)
        guard status == errSecSuccess else {
            throw CryptoError.keychainFailure(status)
        }
    }

    /// Deletes the stored symmetric key. Mainly used for testing or logout flows.
    func reset() throws {
        let query: [CFString: Any] = [
            kSecClass: kSecClassKey,
            kSecAttrApplicationTag: symmetricKeyTag.data(using: .utf8)!,
        ]
        let status = SecItemDelete(query as CFDictionary)
        guard status == errSecSuccess || status == errSecItemNotFound else {
            throw CryptoError.keychainFailure(status)
        }
    }
}

enum CryptoError: Error {
    case keychainFailure(OSStatus)
    case encryptionFailure
    case decryptionFailure
}
