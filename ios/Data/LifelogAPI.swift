import Foundation

struct LifelogAPI {
    let server: String
    let token: String

    func validatedBase() throws -> URL {
        try ConnectionConfig(server: server, token: token).validatedBase()
    }

    func perform(_ relation: String, day: String? = nil, body: Data? = nil) async throws -> Data {
        let base = try validatedBase()
        let entry = base.appendingPathComponent("", isDirectory: true)
        let (method, path): (String, String)
        switch relation {
        case "summary":
            (method, path) = ("GET", "summary")
        case "weekly-report":
            (method, path) = ("GET", "weekly-report")
        case "replace-snapshot":
            (method, path) = ("PUT", "snapshot")
        case "save-report":
            guard let day, day.range(of: #"\A\d{4}-\d{2}-\d{2}\z"#, options: .regularExpression) != nil else {
                throw NSError(domain: "Config", code: 3, userInfo: [NSLocalizedDescriptionKey: "저장할 날짜 형식이 올바르지 않습니다."])
            }
            (method, path) = ("PUT", "reports/\(day)")
        case "delete-data":
            (method, path) = ("DELETE", "data")
        default:
            throw NSError(domain: "Server", code: 0, userInfo: [NSLocalizedDescriptionKey: "지원하지 않는 요청입니다."])
        }
        return try await request(entry.appendingPathComponent(path), method: method, body: body)
    }

    private func request(_ url: URL, method: String, body: Data? = nil, traceId: String = TraceContext.newTraceId()) async throws -> Data {
        var request = URLRequest(url: url)
        request.setValue("ios", forHTTPHeaderField: "X-Platform")
        request.setValue(TimeZone.current.identifier, forHTTPHeaderField: "X-Timezone")
        request.setValue(TraceContext.traceparent(traceId: traceId), forHTTPHeaderField: "traceparent")
        request.httpMethod = method
        request.timeoutInterval = 30
        request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = body
        let (data, response) = try await URLSession.shared.data(for: request, delegate: NoRedirect())
        guard let response = response as? HTTPURLResponse, (200..<300).contains(response.statusCode) else {
            let code = (response as? HTTPURLResponse)?.statusCode ?? 0
            throw NSError(domain: "Server", code: code, userInfo: [NSLocalizedDescriptionKey: "서버 오류 \(code). 주소·토큰·입력 데이터와 서버 실행 상태를 확인하세요."])
        }
        return data
    }
}

struct LifelogAPIGateway: LifelogGateway {
    private let performRequest: (String, String, String, String?, Data?) async throws -> Data

    init(performRequest: @escaping (String, String, String, String?, Data?) async throws -> Data = { server, token, action, day, body in
        try await LifelogAPI(server: server, token: token).perform(action, day: day, body: body)
    }) {
        self.performRequest = performRequest
    }

    func fetchSummaryCounts(connection: ConnectionConfig) async throws -> ServerCounts {
        let data = try await performRequest(connection.server, connection.token, "summary", nil, nil)
        return try JSONDecoder().decode(ServerCounts.self, from: data)
    }

    func fetchWeeklyReport(connection: ConnectionConfig) async throws -> Summary {
        let data = try await performRequest(connection.server, connection.token, "weekly-report", nil, nil)
        return try JSONDecoder().decode(Summary.self, from: data)
    }

    func replaceSnapshot(connection: ConnectionConfig, snapshot: Snapshot) async throws {
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        _ = try await performRequest(connection.server, connection.token, "replace-snapshot", nil, try encoder.encode(snapshot))
    }

    func saveReport(connection: ConnectionConfig, submission: Submission) async throws {
        let body = try JSONEncoder().encode(submission)
        _ = try await performRequest(connection.server, connection.token, "save-report", submission.day, body)
    }

    func deleteData(connection: ConnectionConfig) async throws {
        _ = try await performRequest(connection.server, connection.token, "delete-data", nil, nil)
    }
}

private final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest) async -> URLRequest? {
        nil
    }
}
