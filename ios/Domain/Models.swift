import Foundation

struct ConnectionConfig: Equatable {
    let server: String
    let token: String

    func validatedBase() throws -> URL {
        guard let base = URL(string: server), let host = base.host, !host.isEmpty,
              base.user == nil, base.password == nil, base.query == nil, base.fragment == nil,
              base.scheme == "https" else {
            throw NSError(domain: "Config", code: 1, userInfo: [NSLocalizedDescriptionKey: "HTTPS 서버 주소를 입력하세요."])
        }
        guard token.count >= 32 else {
            throw NSError(domain: "Config", code: 2, userInfo: [NSLocalizedDescriptionKey: "서버와 같은 32자 이상 토큰을 입력하세요."])
        }
        return base
    }

    var isValid: Bool {
        (try? validatedBase()) != nil
    }
}

struct DraftScores: Codable, Equatable {
    let fatigue: Int
    let stress: Int
}

struct Record: Codable {
    let id: String
    let kind: String
    let start: Date
    let end: Date
    let value: Double
    let source: String
    var device: String = "unknown"
}

struct Snapshot: Encodable {
    let timezone: String
    let start: Date
    let end: Date
    let records: [Record]

    var counts: [String: Int] {
        records.reduce(into: [:]) { $0[$1.kind, default: 0] += 1 }
    }
}

struct SelfReport: Codable, Equatable { let fatigue: Int; let stress: Int }

struct DaySummary: Codable, Identifiable, Equatable {
    var id: String { day }
    let day: String
    let weekday: String
    let steps: Double?
    let heart_mean: Double?
    let heart_samples: Int
    let sleep_minutes: Double?
    let sleep_stages: [String: Double]
    let devices: [String]?
    let sources: [String]
    let report: SelfReport?
    let stress_delta: Double?
    let prior_report_days: Int
    let prediction_reason: String
}

struct Summary: Codable, Equatable {
    let snapshot_stored_at: String?
    let synthetic: Bool
    let days: [DaySummary]
    let record_count: Int
    let timezone: String
    let observed_days: Int
    let report_days: Int
}

let snapshotRecordLimit = 50_000

enum UploadWarning: Equatable {
    case empty
    case reduced
}

func uploadWarning(previous: [String: Int], next: [String: Int]) -> UploadWarning? {
    if next.values.allSatisfy({ $0 <= 0 }) {
        return .empty
    }
    let reduced = previous.contains { kind, before in
        before > 0 && next[kind, default: 0] <= before / 2
    }
    return reduced ? .reduced : nil
}

struct ServerCounts: Decodable {
    let counts: [String: Int]
    let record_count: Int
}

struct UploadReview {
    let previous: ServerCounts
    let next: [String: Int]
    let warning: String?

    init(previous: ServerCounts, snapshot: Snapshot) {
        self.previous = previous
        next = snapshot.counts
        switch uploadWarning(previous: previous.counts, next: next) {
        case .empty: warning = "조회 결과가 0건입니다."
        case .reduced: warning = "일부 항목의 건수가 절반 이하로 줄었습니다."
        case nil: warning = nil
        }
    }
}

struct Submission: Encodable, Equatable {
    let submission_id: UUID
    let fatigue: Int
    let stress: Int
    let day: String
    enum CodingKeys: String, CodingKey { case submission_id, fatigue, stress }

    init(submission_id: UUID = UUID(), fatigue: Int, stress: Int, day: String) {
        self.submission_id = submission_id
        self.fatigue = fatigue
        self.stress = stress
        self.day = day
    }
}
