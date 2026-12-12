import Foundation

protocol LocalDraftStore {
    func matches(server: String, token: String) -> Bool
    func select(server: String, token: String)

    func loadPending() -> Submission?
    func savePending(_ submission: Submission)
    func clearPending()

    func loadDraftScores() -> DraftScores?
    func saveDraftScores(fatigue: Int, stress: Int)
    func clearDraftScores()

    func loadSummary() -> Summary?
    func saveSummary(_ summary: Summary)
    func clearSummary()

    func clear()
}

protocol LifelogGateway {
    func fetchSummaryCounts(connection: ConnectionConfig) async throws -> ServerCounts
    func fetchWeeklyReport(connection: ConnectionConfig) async throws -> Summary
    func replaceSnapshot(connection: ConnectionConfig, snapshot: Snapshot) async throws
    func saveReport(connection: ConnectionConfig, submission: Submission) async throws
    func deleteData(connection: ConnectionConfig) async throws
}

protocol HealthDataSource {
    func requestAccess() async throws
    func snapshot() async throws -> Snapshot
}

protocol ConnectionStore {
    func load() -> ConnectionConfig
    func save(_ connection: ConnectionConfig) throws
}
