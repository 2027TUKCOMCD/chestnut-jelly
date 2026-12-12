import SwiftUI

@main struct LifelogApp: App {
    @StateObject private var model: Model
    init() {
        let health = HealthReader()
        let store = UserDefaultsDraftStore()
        let useCases = LifelogUseCases(
            draftStore: store,
            gateway: LifelogAPIGateway(),
            healthSource: health,
            connectionStore: KeychainConnectionStore()
        )
        let initial = useCases.loadInitialConnection()
        _model = StateObject(wrappedValue: Model(token: initial.token, server: initial.server, useCases: useCases))
    }

    var body: some Scene {
        WindowGroup { ContentView(model: model) }
    }
}
