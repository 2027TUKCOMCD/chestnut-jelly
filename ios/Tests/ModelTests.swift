import XCTest
@testable import LifelogCore

private final class FakeHealthDataSource: HealthDataSource {
    private let readBlock: () async throws -> Snapshot
    private let authBlock: () async throws -> Void

    init(readHealth: @escaping () async throws -> Snapshot, authorize: @escaping () async throws -> Void) {
        self.readBlock = readHealth
        self.authBlock = authorize
    }

    func requestAccess() async throws { try await authBlock() }
    func snapshot() async throws -> Snapshot { try await readBlock() }
}

final class ModelTests: XCTestCase {
    private let token = UUID().uuidString

    @MainActor private func makeModel(
        token: String,
        server: String,
        draftStore: LocalDraftStore,
        readHealth: @escaping () async throws -> Snapshot,
        authorize: @escaping () async throws -> Void,
        request: @escaping (String, String, String, String?, Data?) async throws -> Data
    ) -> Model {
        let useCases = LifelogUseCases(
            draftStore: draftStore,
            gateway: LifelogAPIGateway(performRequest: request),
            healthSource: FakeHealthDataSource(readHealth: readHealth, authorize: authorize)
        )
        return Model(token: token, server: server, useCases: useCases)
    }

    func testServerRequiresHTTPSIncludingLoopback() throws {
        for host in ["localhost", "127.0.0.1", "[::1]", "192.168.0.10"] {
            XCTAssertThrowsError(try LifelogAPI(server: "http://\(host):8443", token: token).validatedBase())
            let server = "https://\(host):8443"
            XCTAssertEqual(try LifelogAPI(server: server, token: token).validatedBase().absoluteString, server)
        }
    }

    private func makeStore() -> UserDefaultsDraftStore {
        let suite = "org.capstone.lifelog.tests.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        addTeardownBlock { defaults.removePersistentDomain(forName: suite) }
        return UserDefaultsDraftStore(defaults: defaults)
    }

    @MainActor private func settle(_ model: Model) async {
        while model.busy { await Task.yield() }
    }

    private func sampleSummary(observedDays: Int = 3) -> Summary {
        Summary(
            snapshot_stored_at: "2026-12-21T02:00:00Z",
            synthetic: false,
            days: [
                DaySummary(
                    day: "2026-12-21",
                    weekday: "월",
                    steps: 4500,
                    heart_mean: 68,
                    heart_samples: 12,
                    sleep_minutes: 420,
                    sleep_stages: [:],
                    devices: ["watch"],
                    sources: ["watch"],
                    report: SelfReport(fatigue: 3, stress: 2),
                    stress_delta: nil,
                    prior_report_days: 0,
                    prediction_reason: "오전 11시에 동기화 기록을 기준으로 확인합니다."
                )
            ],
            record_count: 12,
            timezone: "Asia/Seoul",
            observed_days: observedDays,
            report_days: 1
        )
    }

    private func encodeSummary(_ summary: Summary) throws -> Data {
        try JSONEncoder().encode(summary)
    }

    @MainActor func testRetry() async {
        var ids = [String]()
        var days = [String]()
        var scores = [SelfReport]()
        let model = makeModel(token: token, server: "https://example.local", draftStore: makeStore(), readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, action, day, data in
            guard action == "save-report" else { throw URLError(.cannotConnectToHost) }
            days.append(try XCTUnwrap(day))
            let data = try XCTUnwrap(data)
            scores.append(try JSONDecoder().decode(SelfReport.self, from: data))
            let body = try JSONSerialization.jsonObject(with: data) as! [String: Any]
            ids.append(body["submission_id"] as! String)
            if ids.count == 1 { throw URLError(.timedOut) }
            return Data()
        }
        let selected = Calendar(identifier: .gregorian).date(from: DateComponents(year: 2026, month: 12, day: 21))!
        model.fatigue = 1
        model.stress = 5
        model.submitReport(on: selected)
        await settle(model)
        XCTAssertNotNil(model.pending)
        model.submitReport()
        await settle(model)
        XCTAssertEqual(ids[0], ids[1])
        XCTAssertEqual(days, ["2026-12-21", "2026-12-21"])
        XCTAssertNil(model.pending)
        XCTAssertTrue(model.message.contains("저장 완료"))
        model.fatigue = 5
        model.stress = 1
        model.submitReport(on: selected)
        await settle(model)
        XCTAssertNotEqual(ids[1], ids[2])
        XCTAssertEqual(days[2], "2026-12-21")
        let original = SelfReport(fatigue: 1, stress: 5)
        XCTAssertEqual(scores, [original, original, SelfReport(fatigue: 5, stress: 1)])
    }

    @MainActor func testAccountAndServerSwitchClearPersistedDrafts() async throws {
        let store = makeStore()
        let summaryData = try encodeSummary(sampleSummary())
        let model = makeModel(token: token, server: "https://a.local", draftStore: store,
                          readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, action, _, _ in
            if action == "weekly-report" { return summaryData }
            throw URLError(.timedOut)
        }
        model.loadSummary()
        await settle(model)
        model.fatigue = 5
        model.stress = 1
        XCTAssertEqual(store.loadDraftScores(), DraftScores(fatigue: 5, stress: 1))
        model.submitReport()
        await settle(model)
        XCTAssertNotNil(store.loadPending())
        XCTAssertNotNil(store.loadSummary())
        XCTAssertNil(store.loadDraftScores())

        model.token = UUID().uuidString
        XCTAssertNil(model.pending)
        XCTAssertNil(model.summary)
        XCTAssertNil(store.loadPending())
        XCTAssertNil(store.loadSummary())
        XCTAssertNil(store.loadDraftScores())

        model.loadSummary()
        await settle(model)
        model.submitReport()
        await settle(model)
        model.server = "https://b.local"
        XCTAssertNil(store.loadPending())
        XCTAssertNil(store.loadSummary())
        XCTAssertNil(store.loadDraftScores())

        model.stress = 4
        XCTAssertEqual(store.loadDraftScores(), DraftScores(fatigue: 3, stress: 4))
        model.server = "https://c.local"
        XCTAssertNil(store.loadDraftScores())
    }

    @MainActor func testInvalidConnectionCannotLeaveDraftForPreviousAccount() async {
        let store = makeStore()
        func launch() -> Model {
            makeModel(token: token, server: "https://a.local", draftStore: store,
                  readHealth: { throw URLError(.cancelled) }, authorize: {}) { _, _, _, _, _ in
                XCTFail("An invalid connection must not send a request")
                return Data()
            }
        }
        let model = launch()
        model.token = ""
        model.stress = 5
        model.submitReport()
        await settle(model)
        XCTAssertNil(store.loadDraftScores())
        XCTAssertNil(store.loadPending())
        let restarted = launch()
        XCTAssertNil(restarted.pending)
        XCTAssertEqual(restarted.stress, 3)
    }

    @MainActor func testUnscopedDataIsNotAdoptedByFirstAccount() {
        let store = makeStore()
        store.savePending(Submission(fatigue: 2, stress: 1, day: "2026-12-21"))
        store.saveSummary(sampleSummary())
        let model = makeModel(token: token, server: "https://a.local", draftStore: store,
                          readHealth: { throw URLError(.cancelled) }, authorize: {}) { _, _, _, _, _ in Data() }
        XCTAssertNil(model.pending)
        XCTAssertNil(model.summary)
        model.stress = 4
        XCTAssertNil(store.loadPending())
        XCTAssertNil(store.loadSummary())
    }

    @MainActor func testDifferentOwnerAtLaunchCannotRestorePendingOrSummary() async throws {
        let store = makeStore()
        let data = try encodeSummary(sampleSummary())
        let first = makeModel(token: token, server: "https://a.local", draftStore: store,
                          readHealth: { throw URLError(.cancelled) }, authorize: {}) { _, _, action, _, _ in
            if action == "weekly-report" { return data }
            throw URLError(.timedOut)
        }
        first.loadSummary()
        await settle(first)
        first.submitReport()
        await settle(first)
        XCTAssertNotNil(store.loadPending())
        XCTAssertNotNil(store.loadSummary())
        let other = makeModel(token: UUID().uuidString, server: first.server, draftStore: store,
                          readHealth: { throw URLError(.cancelled) }, authorize: {}) { _, _, _, _, _ in Data() }
        XCTAssertNil(other.pending)
        XCTAssertNil(other.summary)
        other.token = token
        XCTAssertEqual(other.pending, first.pending)
        XCTAssertEqual(other.summary, first.summary)
    }

    @MainActor func testPendingAndDraftScoresSurviveRestartAndClearOnSuccess() async throws {
        let store = makeStore()
        var ids = [String]()
        let firstRun = makeModel(token: token, server: "https://a.local", draftStore: store,
                             readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, _, _, data in
            let body = try JSONSerialization.jsonObject(with: XCTUnwrap(data)) as! [String: Any]
            ids.append(body["submission_id"] as! String)
            throw URLError(.timedOut)
        }
        firstRun.fatigue = 4
        firstRun.stress = 2
        firstRun.submitReport()
        await settle(firstRun)
        let savedPending = try XCTUnwrap(firstRun.pending)

        let updatedSummary = sampleSummary(observedDays: 6)
        let updatedData = try encodeSummary(updatedSummary)
        let restarted = makeModel(token: token, server: "https://a.local", draftStore: store,
                              readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, action, _, data in
            if action == "save-report" {
                let body = try JSONSerialization.jsonObject(with: XCTUnwrap(data)) as! [String: Any]
                ids.append(body["submission_id"] as! String)
                return Data(#"{"saved":true}"#.utf8)
            }
            return updatedData
        }
        XCTAssertEqual(restarted.pending, savedPending)
        XCTAssertEqual(restarted.fatigue, 4)
        XCTAssertEqual(restarted.stress, 2)

        restarted.submitReport()
        await settle(restarted)
        XCTAssertEqual(ids.count, 2)
        XCTAssertEqual(ids[0], ids[1])
        XCTAssertNil(restarted.pending)
        XCTAssertNil(store.loadPending())
        XCTAssertNil(store.loadDraftScores())
        XCTAssertEqual(store.loadSummary(), updatedSummary)
    }

    @MainActor func testCachedSummaryPersistsAcrossRestartAndSurvivesOfflineRefresh() async throws {
        let store = makeStore()
        let cached = sampleSummary(observedDays: 5)
        let summaryData = try encodeSummary(cached)
        let online = makeModel(token: token, server: "https://a.local", draftStore: store,
                           readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, action, _, _ in
            XCTAssertEqual(action, "weekly-report")
            return summaryData
        }
        online.loadSummary()
        await settle(online)
        XCTAssertEqual(online.summary, cached)

        let offline = makeModel(token: token, server: "https://a.local", draftStore: store,
                            readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, _, _, _ in throw URLError(.notConnectedToInternet)
        }
        XCTAssertEqual(offline.summary, cached)
        offline.loadSummary()
        await settle(offline)
        XCTAssertEqual(offline.summary, cached)
    }

    @MainActor func testWriteSuccessClearsStaleSummaryWhenRefreshFails() async throws {
        let store = makeStore()
        let summaryData = try encodeSummary(sampleSummary())
        var failRefresh = false
        let model = makeModel(token: token, server: "https://a.local", draftStore: store,
                          readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, action, _, _ in
            switch action {
            case "weekly-report":
                if failRefresh { throw URLError(.timedOut) }
                return summaryData
            default:
                return Data(#"{"ok":true}"#.utf8)
            }
        }
        model.loadSummary()
        await settle(model)
        XCTAssertNotNil(store.loadSummary())

        failRefresh = true
        model.submitReport()
        await settle(model)
        XCTAssertNil(model.summary)
        XCTAssertNil(store.loadSummary())
        XCTAssertTrue(model.message.contains("요약 갱신 실패"))
    }

    @MainActor func testDeleteClearsDraftAndSummaryOnlyAfterSuccess() async {
        let store = makeStore()
        let pending = Submission(fatigue: 5, stress: 2, day: "2026-12-21")
        let summary = sampleSummary()
        store.select(server: "https://a.local", token: token)
        store.savePending(pending)
        store.saveDraftScores(fatigue: 5, stress: 2)
        store.saveSummary(summary)
        var failDelete = true
        let model = makeModel(token: token, server: "https://a.local", draftStore: store,
                          readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, action, _, _ in
            XCTAssertEqual(action, "delete-data")
            if failDelete { throw URLError(.notConnectedToInternet) }
            return Data(#"{"deleted":true}"#.utf8)
        }
        model.deleteData()
        await settle(model)
        XCTAssertEqual(model.pending, pending)
        XCTAssertEqual(store.loadPending(), pending)
        XCTAssertEqual(store.loadDraftScores()?.fatigue, 5)
        XCTAssertEqual(model.summary, summary)
        XCTAssertEqual(store.loadSummary(), summary)

        failDelete = false
        model.deleteData()
        await settle(model)
        XCTAssertNil(model.pending)
        XCTAssertNil(model.summary)
        XCTAssertEqual(model.fatigue, 3)
        XCTAssertNil(store.loadDraftScores())
        XCTAssertNil(store.loadPending())
        XCTAssertNil(store.loadSummary())
    }

    @MainActor func testDiscardPendingPreservesSummary() async throws {
        let store = makeStore()
        let summaryData = try encodeSummary(sampleSummary())
        let model = makeModel(token: token, server: "https://a.local", draftStore: store,
                          readHealth: { throw URLError(.cancelled) }, authorize: {}) {
            _, _, action, _, _ in
            if action == "weekly-report" { return summaryData }
            throw URLError(.timedOut)
        }
        model.loadSummary()
        await settle(model)
        model.submitReport()
        await settle(model)
        XCTAssertNotNil(store.loadPending())

        model.discardPending()
        XCTAssertNil(model.pending)
        XCTAssertNil(store.loadPending())
        XCTAssertNotNil(store.loadSummary())
    }

    func testUserDefaultsDraftStoreRoundTripAndCorruptRecovery() throws {
        let suiteName = "org.capstone.lifelog.tests.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))
        defer { defaults.removePersistentDomain(forName: suiteName) }
        defaults.set("https://keep.local", forKey: "server")

        let store = UserDefaultsDraftStore(defaults: defaults)
        let pending = Submission(fatigue: 4, stress: 2, day: "2026-12-21")
        let summary = sampleSummary(observedDays: 7)
        store.savePending(pending)
        store.saveDraftScores(fatigue: 4, stress: 2)
        store.saveSummary(summary)

        let reopened = UserDefaultsDraftStore(defaults: defaults)
        XCTAssertEqual(reopened.loadPending(), pending)
        XCTAssertEqual(reopened.loadDraftScores(), DraftScores(fatigue: 4, stress: 2))
        XCTAssertEqual(reopened.loadSummary(), summary)

        defaults.set(Data("{corrupt".utf8), forKey: "lifelog.draft.pending")
        defaults.set(Data("{corrupt".utf8), forKey: "lifelog.draft.scores")
        defaults.set(Data("{corrupt".utf8), forKey: "lifelog.draft.summary")
        XCTAssertNil(reopened.loadPending())
        XCTAssertNil(reopened.loadDraftScores())
        XCTAssertNil(reopened.loadSummary())

        store.savePending(pending)
        store.saveSummary(summary)
        store.clear()
        XCTAssertNil(store.loadPending())
        XCTAssertNil(store.loadSummary())
        XCTAssertEqual(defaults.string(forKey: "server"), "https://keep.local")
    }

    func testTraceContextGeneratesAndValidatesW3CTraceparent() {
        let traceId = TraceContext.newTraceId()
        let first = TraceContext.traceparent(traceId: traceId)
        let second = TraceContext.traceparent(traceId: traceId)
        XCTAssertTrue(TraceContext.isValidTraceparent(first))
        XCTAssertTrue(TraceContext.isValidTraceparent(second))
        XCTAssertEqual(first.split(separator: "-")[1], second.split(separator: "-")[1])
        XCTAssertNotEqual(first.split(separator: "-")[2], second.split(separator: "-")[2])
        XCTAssertFalse(TraceContext.isValidTraceparent("00-\(String(repeating: "0", count: 32))-1111111111111111-01"))
        XCTAssertFalse(TraceContext.isValidTraceparent("00-11111111111111111111111111111111-\(String(repeating: "0", count: 16))-01"))
        XCTAssertFalse(TraceContext.isValidTraceparent("bad-header"))
    }

    private func sample(_ n: Int) -> Snapshot {
        let record = Record(id: "sample", kind: "heart", start: Date(), end: Date(), value: 70, source: "demo")
        return Snapshot(timezone: "UTC", start: Date(), end: Date(), records: Array(repeating: record, count: n))
    }

    @MainActor func testPreviewCountsZeroStepsAsOneRecord() async {
        let now = Date()
        let start = Calendar.current.startOfDay(for: now)
        let steps = Record(id: "s", kind: "steps", start: start, end: now, value: 0, source: "demo")
        let sleep = Record(id: "z", kind: "sleep", start: start, end: now, value: 1, source: "demo")
        let records = [steps, sleep] + sample(1).records
        let model = makeModel(token: "", server: "https://", draftStore: makeStore(), readHealth: {
            Snapshot(timezone: TimeZone.current.identifier, start: start, end: now, records: records)
        }, authorize: {}) { _, _, _, _, _ in
            XCTFail("Preview should work offline")
            throw URLError(.notConnectedToInternet)
        }
        model.loadDevice()
        await settle(model)
        XCTAssertEqual(model.snapshot?.counts, ["steps": 1, "sleep": 1, "heart": 1])
        XCTAssertFalse(model.message.contains("읽기 권한"))
    }

    func testUploadWarnings() {
        XCTAssertEqual(snapshotRecordLimit, 50_000)
        XCTAssertEqual(uploadWarning(previous: [:], next: [:]), .empty)
        XCTAssertEqual(uploadWarning(previous: ["heart": 7, "steps": 1], next: ["heart": 0, "steps": 0]), .empty)
        for (before, after, expected) in [(6, 3, UploadWarning.reduced), (5, 2, .reduced)] {
            XCTAssertEqual(uploadWarning(previous: ["heart": before, "steps": 0], next: ["heart": after, "steps": 0]), expected)
        }
        XCTAssertNil(uploadWarning(previous: ["heart": 5, "steps": 0], next: ["heart": 3, "steps": 0]))
        XCTAssertNil(uploadWarning(previous: ["heart": 0, "steps": 0], next: ["heart": 1, "steps": 0]))
        XCTAssertEqual(uploadWarning(previous: ["heart": 1, "steps": 1], next: ["heart": 100]), .reduced)

        let previous = ServerCounts(counts: ["heart": 4], record_count: 4)
        XCTAssertEqual(UploadReview(previous: previous, snapshot: sample(0)).warning, "조회 결과가 0건입니다.")
        XCTAssertNotNil(UploadReview(previous: previous, snapshot: sample(2)).warning)
        XCTAssertNil(UploadReview(previous: previous, snapshot: sample(3)).warning)
        let steps = ServerCounts(counts: ["steps": 1], record_count: 1)
        XCTAssertNotNil(UploadReview(previous: steps, snapshot: sample(8)).warning)
    }

    @MainActor func testCancelWarningKeepsPreviewWithoutReplacingServerRecords() async {
        for count in [0, 2] {
            var actions: [String] = []
            let model = makeModel(token: token, server: "https://example.local", draftStore: makeStore(),
                              readHealth: { self.sample(count) }, authorize: {}) { _, _, action, _, body in
                actions.append(action)
                XCTAssertNil(body)
                return Data(#"{"counts":{"heart":4},"record_count":4}"#.utf8)
            }
            model.loadDevice()
            await settle(model)
            XCTAssertEqual(model.snapshot?.counts, count == 0 ? [:] : ["heart": count])
            XCTAssertTrue(model.message.contains("읽기 권한"))
            model.sendSnapshot()
            await settle(model)
            XCTAssertTrue(actions.isEmpty)
            model.prepareUpload()
            await settle(model)
            XCTAssertEqual(model.review?.next, model.snapshot?.counts)
            XCTAssertNotNil(model.review?.warning)
            model.cancelUpload()
            XCTAssertNil(model.review)
            model.sendSnapshot()
            await settle(model)
            XCTAssertEqual(model.snapshot?.records.count, count)
            XCTAssertEqual(actions, ["summary"])
        }
    }

    @MainActor func testOversizedReloadClearsSnapshotAndReview() async {
        var size = 50_000
        let model = makeModel(token: token, server: "https://example.local", draftStore: makeStore(), readHealth: { self.sample(size) }, authorize: {}) {
            _, _, action, _, _ in
            XCTAssertEqual(action, "summary")
            return Data(#"{"counts":{"heart":1},"record_count":1}"#.utf8)
        }
        model.loadDevice()
        await settle(model)
        model.prepareUpload()
        await settle(model)
        XCTAssertEqual(model.review?.next["heart"], 50_000)
        size += 1
        model.loadDevice()
        await settle(model)
        XCTAssertNil(model.snapshot)
        XCTAssertNil(model.review)
        XCTAssertTrue(model.message.contains("한도"))
        model.sendSnapshot()
        await settle(model)
    }

    func testUseCasesOperateDirectlyWithoutViewModel() async throws {
        final class MemoryConnectionStore: ConnectionStore {
            var stored = ConnectionConfig(server: "https://", token: "")
            var saveCount = 0
            func load() -> ConnectionConfig { stored }
            func save(_ connection: ConnectionConfig) throws {
                stored = connection
                saveCount += 1
            }
        }

        let store = makeStore()
        let connectionStore = MemoryConnectionStore()
        let connection = ConnectionConfig(server: "https://example.local", token: token)
        let summaryData = try encodeSummary(sampleSummary())
        var capturedSubmission: Submission?
        var failWeekly = false
        let useCases = LifelogUseCases(
            draftStore: store,
            gateway: LifelogAPIGateway { _, _, action, _, body in
                switch action {
                case "summary":
                    return Data(#"{"counts":{"heart":1},"record_count":1}"#.utf8)
                case "weekly-report":
                    if failWeekly { throw URLError(.timedOut) }
                    return summaryData
                case "save-report":
                    let json = try JSONSerialization.jsonObject(with: XCTUnwrap(body)) as! [String: Any]
                    capturedSubmission = Submission(
                        submission_id: try XCTUnwrap(UUID(uuidString: json["submission_id"] as! String)),
                        fatigue: json["fatigue"] as! Int,
                        stress: json["stress"] as! Int,
                        day: "2026-12-21"
                    )
                    return Data(#"{"saved":true}"#.utf8)
                case "delete-data":
                    return Data(#"{"deleted":true}"#.utf8)
                default:
                    return Data()
                }
            },
            healthSource: FakeHealthDataSource(readHealth: { self.sample(1) }, authorize: {}),
            connectionStore: connectionStore
        )

        // Failed read does not overwrite stored credentials.
        failWeekly = true
        do {
            _ = try await useCases.refreshSummary(for: connection)
            XCTFail("Expected timeout")
        } catch {}
        XCTAssertEqual(connectionStore.saveCount, 0)

        failWeekly = false
        let outcome = try await useCases.loadDeviceSnapshot()
        let snapshot = try XCTUnwrap(outcome.snapshot)
        let review = try await useCases.prepareUpload(for: connection, snapshot: snapshot)
        XCTAssertNil(review.warning)
        XCTAssertEqual(connectionStore.stored, connection)

        let selected = Calendar(identifier: .gregorian).date(from: DateComponents(year: 2026, month: 12, day: 21))!
        var createdPending: Submission?
        let savedOutcome = try await useCases.saveReport(
            for: connection,
            existing: nil,
            fatigue: 2,
            stress: 4,
            on: selected,
            onPendingCreated: { createdPending = $0 }
        )
        XCTAssertEqual(createdPending, capturedSubmission)
        XCTAssertNil(store.loadPending())
        XCTAssertNotNil(savedOutcome.summary)
        XCTAssertEqual(useCases.loadInitialConnection(), connection)

        // Post-write refresh failure clears stale summary directly in the use case.
        failWeekly = true
        let uploadOutcome = try await useCases.uploadSnapshot(for: connection, snapshot: snapshot)
        XCTAssertNil(uploadOutcome.summary)
        XCTAssertNil(store.loadSummary())
        XCTAssertTrue(uploadOutcome.message.contains("요약 갱신 실패"))

        let cleared = try await useCases.deleteAllData(for: connection)
        XCTAssertNil(cleared.summary)
        XCTAssertEqual(useCases.loadInitialConnection(), ConnectionConfig(server: connection.server, token: ""))
    }

    func testCleanArchitectureBoundariesAreRespected() throws {
        let iosRoot = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
        let fm = FileManager.default

        func swiftFiles(in subdir: String, excluding: Set<String> = []) throws -> [URL] {
            let dir = iosRoot.appendingPathComponent(subdir)
            let items = try fm.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)
            return items.filter { $0.pathExtension == "swift" && !excluding.contains($0.lastPathComponent) }
        }

        let domainFiles = try swiftFiles(in: "Domain")
        XCTAssertFalse(domainFiles.isEmpty)
        for file in domainFiles {
            let source = try String(contentsOf: file, encoding: .utf8)
            for forbidden in [
                "import SwiftUI", "import Charts", "import HealthKit", "import Security", "import CryptoKit",
                "HealthReader", "LifelogAPI", "LifelogAPIGateway", "UserDefaultsDraftStore",
                "TokenStore", "KeychainConnectionStore", "TraceContext", "UserDefaults", "ContentView"
            ] {
                XCTAssertFalse(source.contains(forbidden), "\(file.lastPathComponent) references \(forbidden)")
            }
        }

        let presentationFiles = try swiftFiles(in: "App", excluding: ["LifelogApp.swift"])
        XCTAssertFalse(presentationFiles.isEmpty)
        for file in presentationFiles {
            let source = try String(contentsOf: file, encoding: .utf8)
            for forbidden in [
                "import HealthKit", "import Security", "import CryptoKit",
                "HealthReader", "LifelogAPI", "LifelogAPIGateway", "UserDefaultsDraftStore",
                "TokenStore", "KeychainConnectionStore", "UserDefaults"
            ] {
                XCTAssertFalse(source.contains(forbidden), "\(file.lastPathComponent) references \(forbidden)")
            }
        }

        let dataFiles = try swiftFiles(in: "Data")
        XCTAssertFalse(dataFiles.isEmpty)
        for file in dataFiles {
            let source = try String(contentsOf: file, encoding: .utf8)
            for forbidden in ["import SwiftUI", "import Charts", "ContentView"] {
                XCTAssertFalse(source.contains(forbidden), "\(file.lastPathComponent) references \(forbidden)")
            }
        }

        let apiSource = try String(
            contentsOf: iosRoot.appendingPathComponent("Data/LifelogAPI.swift"),
            encoding: .utf8
        )
        XCTAssertFalse(apiSource.contains("TokenStore"), "LifelogAPI must not persist tokens")
        XCTAssertFalse(apiSource.contains("UserDefaults"), "LifelogAPI must not persist settings")
    }
}
