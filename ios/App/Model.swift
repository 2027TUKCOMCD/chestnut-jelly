import SwiftUI

@MainActor final class Model: ObservableObject {
    @Published var token: String { didSet { if token != oldValue { changeConnection(server, oldValue) } } }
    @Published var server: String { didSet { if server != oldValue { changeConnection(oldValue, token) } } }
    @Published private(set) var message = "설정에서 서버 연결과 건강 앱 권한을 확인하세요."
    @Published private(set) var busy = false
    @Published private(set) var snapshot: Snapshot?
    @Published private(set) var summary: Summary?
    @Published var fatigue = 3 {
        didSet {
            let clamped = min(max(fatigue, 1), 5)
            if fatigue != clamped { fatigue = clamped; return }
            saveScores()
        }
    }
    @Published var stress = 3 {
        didSet {
            let clamped = min(max(stress, 1), 5)
            if stress != clamped { stress = clamped; return }
            saveScores()
        }
    }
    @Published private(set) var review: UploadReview?
    @Published private(set) var pending: Submission?
    private let useCases: LifelogUseCases
    private var isResetting = false

    init(token: String, server: String, useCases: LifelogUseCases) {
        self.token = token
        self.server = server
        self.useCases = useCases
        apply(useCases.restoreState(for: connection))
    }

    private var connection: ConnectionConfig {
        ConnectionConfig(server: server, token: token)
    }

    private func ensureUnchanged(_ captured: ConnectionConfig) throws {
        guard captured == connection else { throw CancellationError() }
    }

    private func apply(_ restored: RestoredState) {
        isResetting = true
        defer { isResetting = false }
        snapshot = nil
        review = nil
        summary = restored.summary
        pending = restored.pending
        fatigue = restored.fatigue
        stress = restored.stress
    }

    private func saveScores() {
        guard !isResetting else { return }
        useCases.saveDraftScores(for: connection, hasPending: pending != nil, fatigue: fatigue, stress: stress)
    }

    private func changeConnection(_ oldServer: String, _ oldToken: String) {
        let restored = useCases.switchConnection(
            from: ConnectionConfig(server: oldServer, token: oldToken),
            to: connection
        )
        apply(restored)
        message = "연결 정보를 확인하고 주간 회고를 불러오세요."
    }

    private func run(_ operation: @escaping () async throws -> Void) {
        guard !busy else { return }
        busy = true
        Task {
            defer { busy = false }
            do { try await operation() }
            catch { message = error.localizedDescription }
        }
    }

    func requestAccess() {
        run {
            try await self.useCases.requestHealthAccess()
            self.message = "권한 요청 절차 완료. 실제 접근 가능 여부는 기록을 조회하여 확인하세요."
        }
    }

    func loadSummary() {
        run {
            let captured = self.connection
            let outcome = try await self.useCases.refreshSummary(
                for: captured,
                verifyUnchanged: { try self.ensureUnchanged(captured) }
            )
            self.summary = outcome.summary
            self.message = outcome.message
        }
    }

    func loadDevice() {
        run {
            self.review = nil
            self.snapshot = nil
            let outcome = try await self.useCases.loadDeviceSnapshot()
            self.snapshot = outcome.snapshot
            self.message = outcome.message
        }
    }

    func prepareUpload() {
        run {
            guard let snapshot = self.snapshot else { return }
            let captured = self.connection
            let review = try await self.useCases.prepareUpload(for: captured, snapshot: snapshot)
            try self.ensureUnchanged(captured)
            self.review = review
        }
    }

    func discardPending() {
        pending = nil
        useCases.discardPending()
    }

    func cancelUpload() { review = nil }

    func sendSnapshot() {
        run {
            guard let snapshot = self.snapshot, self.review != nil else { return }
            self.review = nil
            let captured = self.connection
            let outcome = try await self.useCases.uploadSnapshot(
                for: captured,
                snapshot: snapshot,
                verifyUnchanged: { try self.ensureUnchanged(captured) }
            )
            self.snapshot = nil
            self.summary = outcome.summary
            self.message = outcome.message
        }
    }

    func submitReport(on date: Date = Date()) {
        run {
            let captured = self.connection
            let outcome = try await self.useCases.saveReport(
                for: captured,
                existing: self.pending,
                fatigue: self.fatigue,
                stress: self.stress,
                on: date,
                onPendingCreated: { self.pending = $0 },
                verifyUnchanged: { try self.ensureUnchanged(captured) }
            )
            self.pending = nil
            self.summary = outcome.summary
            self.message = outcome.message
        }
    }

    func deleteData() {
        run {
            let captured = self.connection
            let restored = try await self.useCases.deleteAllData(
                for: captured,
                verifyUnchanged: { try self.ensureUnchanged(captured) }
            )
            self.apply(restored)
            self.message = "서버 기록 삭제 완료"
        }
    }
}
