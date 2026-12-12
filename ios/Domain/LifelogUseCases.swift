import Foundation

struct RestoredState {
    let summary: Summary?
    let pending: Submission?
    let fatigue: Int
    let stress: Int
}

struct RefreshOutcome {
    let summary: Summary?
    let message: String
}

struct DeviceLoadOutcome {
    let snapshot: Snapshot?
    let message: String
}

final class LifelogUseCases {
    private let draftStore: LocalDraftStore
    private let gateway: LifelogGateway
    private let healthSource: HealthDataSource
    private let connectionStore: ConnectionStore?

    init(
        draftStore: LocalDraftStore,
        gateway: LifelogGateway,
        healthSource: HealthDataSource,
        connectionStore: ConnectionStore? = nil
    ) {
        self.draftStore = draftStore
        self.gateway = gateway
        self.healthSource = healthSource
        self.connectionStore = connectionStore
    }

    func loadInitialConnection() -> ConnectionConfig {
        guard let stored = connectionStore?.load() else {
            return ConnectionConfig(server: "https://", token: "")
        }
        let savedToken = draftStore.matches(server: stored.server, token: stored.token) ? stored.token : ""
        return ConnectionConfig(server: stored.server, token: savedToken)
    }

    func restoreState(for connection: ConnectionConfig) -> RestoredState {
        let matches = connection.isValid && draftStore.matches(server: connection.server, token: connection.token)
        let pending = matches ? draftStore.loadPending() : nil
        let scores = matches ? draftStore.loadDraftScores() : nil
        return RestoredState(
            summary: matches ? draftStore.loadSummary() : nil,
            pending: pending,
            fatigue: pending?.fatigue ?? scores?.fatigue ?? 3,
            stress: pending?.stress ?? scores?.stress ?? 3
        )
    }

    func switchConnection(from previous: ConnectionConfig, to next: ConnectionConfig) -> RestoredState {
        if draftStore.matches(server: previous.server, token: previous.token) {
            draftStore.clear()
        }
        return restoreState(for: next)
    }

    func saveDraftScores(for connection: ConnectionConfig, hasPending: Bool, fatigue: Int, stress: Int) {
        guard connection.isValid, !hasPending else { return }
        draftStore.select(server: connection.server, token: connection.token)
        draftStore.saveDraftScores(fatigue: fatigue, stress: stress)
    }

    func requestHealthAccess() async throws {
        try await healthSource.requestAccess()
    }

    func refreshSummary(
        for connection: ConnectionConfig,
        successMessage: String? = nil,
        verifyUnchanged: () throws -> Void = {}
    ) async throws -> RefreshOutcome {
        do {
            _ = try connection.validatedBase()
            let fetched = try await gateway.fetchWeeklyReport(connection: connection)
            try verifyUnchanged()
            if successMessage == nil {
                try connectionStore?.save(connection)
            }
            draftStore.select(server: connection.server, token: connection.token)
            draftStore.saveSummary(fetched)
            return RefreshOutcome(summary: fetched, message: successMessage ?? "서버 조회 완료")
        } catch is CancellationError {
            throw CancellationError()
        } catch {
            guard let successMessage else { throw error }
            if draftStore.matches(server: connection.server, token: connection.token) {
                draftStore.clearSummary()
            }
            return RefreshOutcome(
                summary: nil,
                message: "\(successMessage) · 요약 갱신 실패. 서버 요약을 다시 불러오세요."
            )
        }
    }

    func loadDeviceSnapshot() async throws -> DeviceLoadOutcome {
        let data = try await healthSource.snapshot()
        let limit = snapshotRecordLimit
        guard data.records.count <= limit else {
            return DeviceLoadOutcome(
                snapshot: nil,
                message: "조회 결과가 서버 한도 \(limit.formatted())건을 초과합니다."
            )
        }
        let message = data.counts.count < 3
            ? "0건인 항목은 건강 앱의 기록, 기기 동기화 상태와 읽기 권한을 확인하세요."
            : "전송 전 항목별 건수를 확인하세요."
        return DeviceLoadOutcome(snapshot: data, message: message)
    }

    func prepareUpload(for connection: ConnectionConfig, snapshot: Snapshot) async throws -> UploadReview {
        _ = try connection.validatedBase()
        let previous = try await gateway.fetchSummaryCounts(connection: connection)
        try connectionStore?.save(connection)
        return UploadReview(previous: previous, snapshot: snapshot)
    }

    func uploadSnapshot(
        for connection: ConnectionConfig,
        snapshot: Snapshot,
        verifyUnchanged: () throws -> Void = {}
    ) async throws -> RefreshOutcome {
        _ = try connection.validatedBase()
        try await gateway.replaceSnapshot(connection: connection, snapshot: snapshot)
        try verifyUnchanged()
        try connectionStore?.save(connection)
        return try await refreshSummary(
            for: connection,
            successMessage: "전송 완료",
            verifyUnchanged: verifyUnchanged
        )
    }

    func saveReport(
        for connection: ConnectionConfig,
        existing: Submission?,
        fatigue: Int,
        stress: Int,
        on date: Date,
        onPendingCreated: (Submission) -> Void = { _ in },
        verifyUnchanged: () throws -> Void = {}
    ) async throws -> RefreshOutcome {
        _ = try connection.validatedBase()
        let formatter = DateFormatter()
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd"
        let body = existing ?? Submission(fatigue: fatigue, stress: stress, day: formatter.string(from: date))
        try connectionStore?.save(connection)
        draftStore.select(server: connection.server, token: connection.token)
        draftStore.savePending(body)
        draftStore.clearDraftScores()
        onPendingCreated(body)
        try await gateway.saveReport(connection: connection, submission: body)
        draftStore.clearPending()
        draftStore.clearDraftScores()
        try verifyUnchanged()
        return try await refreshSummary(
            for: connection,
            successMessage: "\(body.day) 자가 기록 저장 완료",
            verifyUnchanged: verifyUnchanged
        )
    }

    func discardPending() {
        draftStore.clearPending()
    }

    func deleteAllData(
        for connection: ConnectionConfig,
        verifyUnchanged: () throws -> Void = {}
    ) async throws -> RestoredState {
        _ = try connection.validatedBase()
        try await gateway.deleteData(connection: connection)
        try verifyUnchanged()
        try connectionStore?.save(connection)
        if draftStore.matches(server: connection.server, token: connection.token) {
            draftStore.clear()
        }
        return restoreState(for: connection)
    }
}
