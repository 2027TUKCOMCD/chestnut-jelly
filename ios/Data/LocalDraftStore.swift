import CryptoKit
import Foundation

private struct StoredSubmission: Codable {
    let submission_id: UUID
    let fatigue: Int
    let stress: Int
    let day: String

    init(_ submission: Submission) {
        self.submission_id = submission.submission_id
        self.fatigue = submission.fatigue
        self.stress = submission.stress
        self.day = submission.day
    }

    func toSubmission() -> Submission? {
        guard !day.isEmpty, (1...5).contains(fatigue), (1...5).contains(stress) else { return nil }
        return Submission(submission_id: submission_id, fatigue: fatigue, stress: stress, day: day)
    }
}

/// App-private UserDefaults persistence for unsaved self-report drafts and the latest weekly summary.
/// Never stores bearer tokens (Keychain only) or raw HealthKit snapshots.
final class UserDefaultsDraftStore: LocalDraftStore {
    private let defaults: UserDefaults
    private let ownerKey = "lifelog.draft.owner"
    private let pendingKey = "lifelog.draft.pending"
    private let scoresKey = "lifelog.draft.scores"
    private let summaryKey = "lifelog.draft.summary"

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    private func owner(server: String, token: String) -> Data {
        Data(SHA256.hash(data: Data("\(server)\0\(token)".utf8)))
    }

    func matches(server: String, token: String) -> Bool {
        defaults.data(forKey: ownerKey) == owner(server: server, token: token)
    }

    func select(server: String, token: String) {
        if !matches(server: server, token: token) {
            clear()
            defaults.set(owner(server: server, token: token), forKey: ownerKey)
        }
    }

    func loadPending() -> Submission? {
        guard let data = defaults.data(forKey: pendingKey) else { return nil }
        guard let stored = try? JSONDecoder().decode(StoredSubmission.self, from: data),
              let submission = stored.toSubmission() else {
            clearPending()
            return nil
        }
        return submission
    }

    func savePending(_ submission: Submission) {
        guard let data = try? JSONEncoder().encode(StoredSubmission(submission)) else { return }
        defaults.set(data, forKey: pendingKey)
    }

    func clearPending() {
        defaults.removeObject(forKey: pendingKey)
    }

    func loadDraftScores() -> DraftScores? {
        guard let data = defaults.data(forKey: scoresKey) else { return nil }
        guard let scores = try? JSONDecoder().decode(DraftScores.self, from: data),
              (1...5).contains(scores.fatigue),
              (1...5).contains(scores.stress) else {
            clearDraftScores()
            return nil
        }
        return scores
    }

    func saveDraftScores(fatigue: Int, stress: Int) {
        let clamped = DraftScores(fatigue: min(max(fatigue, 1), 5), stress: min(max(stress, 1), 5))
        guard let data = try? JSONEncoder().encode(clamped) else { return }
        defaults.set(data, forKey: scoresKey)
    }

    func clearDraftScores() {
        defaults.removeObject(forKey: scoresKey)
    }

    func loadSummary() -> Summary? {
        guard let data = defaults.data(forKey: summaryKey) else { return nil }
        guard let summary = try? JSONDecoder().decode(Summary.self, from: data),
              !summary.days.isEmpty else {
            clearSummary()
            return nil
        }
        return summary
    }

    func saveSummary(_ summary: Summary) {
        guard let data = try? JSONEncoder().encode(summary) else { return }
        defaults.set(data, forKey: summaryKey)
    }

    func clearSummary() {
        defaults.removeObject(forKey: summaryKey)
    }

    func clear() {
        defaults.removeObject(forKey: ownerKey)
        defaults.removeObject(forKey: pendingKey)
        defaults.removeObject(forKey: scoresKey)
        defaults.removeObject(forKey: summaryKey)
    }
}
