import Foundation
import Security

// Token stays in device-only Keychain; drafts and summaries never include it.
enum TokenStore {
    static let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
        kSecAttrService as String: "Lifelog", kSecAttrAccount as String: "server-token"]
    static func read() -> String {
        var q = query
        q[kSecReturnData as String] = true
        var item: CFTypeRef?
        guard SecItemCopyMatching(q as CFDictionary, &item) == errSecSuccess,
              let data = item as? Data else { return "" }
        return String(data: data, encoding: .utf8) ?? ""
    }
    static func save(_ token: String) throws {
        if read() == token { return }
        SecItemDelete(query as CFDictionary)
        var q = query
        q[kSecValueData as String] = Data(token.utf8)
        q[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
        guard SecItemAdd(q as CFDictionary, nil) == errSecSuccess else {
            throw NSError(domain: "Keychain", code: 1, userInfo: [NSLocalizedDescriptionKey: "토큰 저장 실패"])
        }
    }
}

final class KeychainConnectionStore: ConnectionStore {
    private let defaults: UserDefaults

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    func load() -> ConnectionConfig {
        let server = defaults.string(forKey: "server") ?? "https://"
        return ConnectionConfig(server: server, token: TokenStore.read())
    }

    func save(_ connection: ConnectionConfig) throws {
        try TokenStore.save(connection.token)
        if defaults.string(forKey: "server") != connection.server {
            defaults.set(connection.server, forKey: "server")
        }
    }
}
