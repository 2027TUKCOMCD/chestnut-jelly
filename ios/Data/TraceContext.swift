import Foundation

enum TraceContext {
    private static let zeroTraceId = String(repeating: "0", count: 32)
    private static let zeroSpanId = String(repeating: "0", count: 16)

    static func newTraceId() -> String {
        var generator = SystemRandomNumberGenerator()
        while true {
            let high = generator.next()
            let low = generator.next()
            if high != 0 || low != 0 {
                return String(format: "%016llx%016llx", high, low)
            }
        }
    }

    static func newSpanId() -> String {
        var generator = SystemRandomNumberGenerator()
        while true {
            let value = generator.next()
            if value != 0 {
                return String(format: "%016llx", value)
            }
        }
    }

    static func traceparent(
        traceId: String = newTraceId(),
        spanId: String = newSpanId(),
        sampled: Bool = true
    ) -> String {
        let flags = sampled ? "01" : "00"
        return "00-\(traceId)-\(spanId)-\(flags)"
    }

    static func isValidTraceparent(_ value: String?) -> Bool {
        guard let value,
              value.range(of: #"\A00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}\z"#, options: .regularExpression) != nil else {
            return false
        }
        let parts = value.split(separator: "-")
        return parts.count == 4 && String(parts[1]) != zeroTraceId && String(parts[2]) != zeroSpanId
    }
}
