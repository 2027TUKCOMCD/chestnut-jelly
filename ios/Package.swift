// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "LifelogCore",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "LifelogCore", path: ".",
                exclude: ["Tests", "Configuration", "Lifelog.xcodeproj", "App/ContentView.swift",
                          "App/LifelogApp.swift", "Data/HealthReader.swift"],
                sources: ["Domain/Models.swift", "Domain/Ports.swift", "Domain/LifelogUseCases.swift",
                          "App/Model.swift", "Data/LocalDraftStore.swift",
                          "Data/TraceContext.swift", "Data/LifelogAPI.swift", "Data/TokenStore.swift"]),
        .testTarget(name: "LifelogTests", dependencies: ["LifelogCore"], path: "Tests")
    ]
)
