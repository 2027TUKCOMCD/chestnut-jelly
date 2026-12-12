import Foundation
import HealthKit

final class HealthReader: HealthDataSource {
    let store = HKHealthStore()
    let steps = HKQuantityType(.stepCount)
    let heart = HKQuantityType(.heartRate)
    let sleep = HKCategoryType(.sleepAnalysis)

    func requestAccess() async throws {
        guard HKHealthStore.isHealthDataAvailable() else {
            throw NSError(domain: "HealthKit", code: 1, userInfo: [NSLocalizedDescriptionKey: "이 기기에서는 HealthKit을 사용할 수 없습니다."])
        }
        try await store.requestAuthorization(toShare: [], read: [steps, heart, sleep])
    }
    func samples(_ type: HKSampleType, start: Date, end: Date) async throws -> [HKSample] {
        try await withCheckedThrowingContinuation { continuation in
            let query = HKSampleQuery(sampleType: type,
                predicate: HKQuery.predicateForSamples(withStart: start, end: end, options: []),
                limit: HKObjectQueryNoLimit, sortDescriptors: nil) { _, samples, error in
                if let error { continuation.resume(throwing: error) }
                else { continuation.resume(returning: samples ?? []) }
            }
            store.execute(query)
        }
    }
    func dailySteps(start: Date, end: Date) async throws -> [Record] {
        try await withCheckedThrowingContinuation { continuation in
            let query = HKStatisticsCollectionQuery(quantityType: steps,
                quantitySamplePredicate: HKQuery.predicateForSamples(withStart: start, end: end),
                options: .cumulativeSum, anchorDate: start, intervalComponents: DateComponents(day: 1))
            query.initialResultsHandler = { _, collection, error in
                if let error { continuation.resume(throwing: error); return }
                var records: [Record] = []
                collection?.enumerateStatistics(from: start, to: end) { statistic, _ in
                    guard statistic.startDate < end, let sum = statistic.sumQuantity() else { return }
                    records.append(Record(id: "steps-\(statistic.startDate.timeIntervalSince1970)",
                        kind: "steps", start: statistic.startDate, end: min(statistic.endDate, end),
                        value: sum.doubleValue(for: .count()), source: "HealthKit daily aggregate"))
                }
                continuation.resume(returning: records)
            }
            store.execute(query)
        }
    }
    private func device(_ sample: HKSample) -> String {
        guard let model = sample.device?.model else { return "unknown" }
        if model == "Watch" || model.hasPrefix("Apple Watch") { return "watch" }
        if model.hasPrefix("iPhone") { return "phone" }
        return "unknown"
    }

    func snapshot() async throws -> Snapshot {
        let end = Date()
        let calendar = Calendar.current
        let start = calendar.date(byAdding: .day, value: -6, to: calendar.startOfDay(for: end))!
        var records = try await dailySteps(start: start, end: end)
        let heartSamples = try await samples(heart, start: start, end: end)
        records += heartSamples.compactMap { sample in
            guard let q = sample as? HKQuantitySample, q.startDate >= start, q.startDate < end else { return nil }
            return Record(id: q.uuid.uuidString, kind: "heart", start: q.startDate, end: q.endDate,
                value: q.quantity.doubleValue(for: HKUnit.count().unitDivided(by: .minute())),
                source: q.sourceRevision.source.bundleIdentifier, device: device(q))
        }
        let sleepSamples = try await samples(sleep, start: start, end: end)
        records += sleepSamples.compactMap { sample in
            guard let q = sample as? HKCategorySample, q.endDate > start, q.startDate < end else { return nil }
            return Record(id: q.uuid.uuidString, kind: "sleep", start: max(q.startDate, start), end: min(q.endDate, end),
                value: Double(q.value), source: q.sourceRevision.source.bundleIdentifier, device: device(q))
        }
        return Snapshot(timezone: TimeZone.current.identifier, start: start, end: end, records: records)
    }
}
