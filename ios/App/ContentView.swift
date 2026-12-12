import SwiftUI
import Charts

struct ContentView: View {
    @ObservedObject var model: Model
    @State private var confirmDelete = false
    @State private var confirmLoss = false
    @State private var choosingDay = false
    @State private var tab = 0
    private let ocean = Color(red: 0.02, green: 0.46, blue: 0.41)
    private let plum = Color(red: 0.49, green: 0.34, blue: 0.72)

    var body: some View {
        TabView(selection: $tab) {
            NavigationStack {
                Form { today; scores; sync }
                    .navigationTitle("오늘")
            }.tabItem { Label("오늘", systemImage: "sun.max") }.tag(0)
            NavigationStack {
                Form {
                    Section { Button("주간 회고 불러오기") { model.loadSummary() } }
                    if let week = model.summary {
                        Section("주간 기록 · \(week.timezone)") {
                            if let first = week.days.first, let last = week.days.last {
                                Text("\(first.day) ~ \(last.day)")
                            }
                            Text("건강 기록 \(week.observed_days)/7일 · 자가 기록 \(week.report_days)/7일")
                            trend(week)
                        }
                        ForEach(week.days.reversed()) { day in
                            Section("\(day.day) (\(day.weekday))") { detail(day) }
                        }
                    }
                }.navigationTitle("주간 회고")
            }.tabItem { Label("회고", systemImage: "chart.bar") }.tag(1)
            NavigationStack {
                Form {
                    Section("서버 연결") {
                        TextField("https://서버주소:8443", text: $model.server)
                            .textInputAutocapitalization(.never).autocorrectionDisabled().keyboardType(.URL)
                        SecureField("서버 인증 토큰", text: $model.token)
                            .textInputAutocapitalization(.never).autocorrectionDisabled()
                        Button("주간 회고 불러오기") { model.loadSummary() }
                    }
                    Section("건강 앱") {
                        Button("걸음·심박·수면 읽기 권한 요청") { model.requestAccess() }
                        Text("건강 앱에서 접근 권한을 변경할 수 있습니다.").font(.caption)
                    }
                    Section {
                        Button("서버의 모든 기록 삭제", role: .destructive) { confirmDelete = true }
                    }
                }.navigationTitle("설정")
            }.tabItem { Label("설정", systemImage: "gearshape") }.tag(2)
        }
        .tint(ocean)
        .disabled(model.busy)
        .safeAreaInset(edge: .top, spacing: 0) {
            HStack {
                if model.busy { ProgressView() }
                if model.summary?.synthetic == true { Text("시연용 합성 자료").bold() }
                Text(model.message).textSelection(.enabled)
            }.font(.footnote).padding(10).frame(maxWidth: .infinity).background(.regularMaterial)
        }
        .alert("기존 기록이 사라질 수 있습니다", isPresented: $confirmLoss) {
            Button("취소", role: .cancel) { model.cancelUpload() }
            Button("교체 전송", role: .destructive) { model.sendSnapshot() }
        } message: { Text("권한과 기기 동기화를 확인하세요. 계속하면 조회 기간 중 누락된 자료가 서버 회고에서 사라집니다.") }
        .alert("모든 플랫폼에서 내 서버 기록을 삭제할까요?", isPresented: $confirmDelete) {
            Button("취소", role: .cancel) {}
            Button("모두 삭제", role: .destructive) { model.deleteData() }
        } message: { Text("센서·자가 기록과 분석 결과, 이 앱의 미전송 초안과 저장된 회고가 삭제됩니다. 건강 앱 원본은 남습니다.") }
    }

    private var today: some View {
        Section("일일 건강 기록") {
            if let week = model.summary, let day = week.days.last {
                Text("\(day.day) · \(week.timezone)").font(.caption)
                measurements(day)
                if let report = day.report { Text("저장된 스트레스 \(report.stress) · 피로 \(report.fatigue)") }
                Text("마지막 동기화 \(lastSync(week.snapshot_stored_at))").font(.footnote)
            }
            if model.token.isEmpty || model.server == "https://" {
                Button("설정에서 서버 연결하기") { tab = 2 }
            } else {
                Button("주간 회고 불러오기") { model.loadSummary() }
            }
        }
    }

    private var scores: some View {
        Section("날짜별 자가 기록 · 1 낮음 / 5 높음") {
            if let draft = model.pending {
                Text("\(draft.day) 스트레스 \(draft.stress) · 피로 \(draft.fatigue) 저장 여부를 확인하지 못했습니다.")
                Button("같은 기록 다시 보내기") { model.submitReport() }
                Button("새 응답 작성") { model.discardPending() }
            } else {
                Stepper("스트레스 \(model.stress)", value: $model.stress, in: 1...5)
                Stepper("피로 \(model.fatigue)", value: $model.fatigue, in: 1...5)
                Button("오늘 기록 저장") { model.submitReport() }
                Button("이전 날짜에 저장") { choosingDay = true }
                    .confirmationDialog("스트레스 \(model.stress) · 피로 \(model.fatigue)로 해당 날짜의 점수를 저장하거나 수정합니다.",
                                        isPresented: $choosingDay, titleVisibility: .visible) {
                        ForEach(1...6, id: \.self) { offset in
                            if let day = Calendar.current.date(byAdding: .day, value: -offset, to: Date()) {
                                Button("\(day.formatted(date: .abbreviated, time: .omitted)) 저장") {
                                    model.submitReport(on: day)
                                }
                            }
                        }
                        Button("취소", role: .cancel) {}
                    }
            }
            Text("연구에는 오전 11시부터 접수된 첫 응답을 사용합니다.").font(.caption)
        }
    }

    private var sync: some View {
        Section("최근 7일 동기화") {
            Button("기기 기록 조회") { model.loadDevice() }
            if let snapshot = model.snapshot {
                Text("\(snapshot.timezone) · \(snapshot.records.count)건")
                let counts = model.review?.next ?? snapshot.counts
                ForEach(["steps", "heart", "sleep"], id: \.self) { kind in
                    let label = ["steps": "걸음", "heart": "심박", "sleep": "수면"][kind]!
                    let count = counts[kind, default: 0]
                    if let review = model.review {
                        Text("\(label) \(review.previous.counts[kind, default: 0]) → \(count)건")
                    } else {
                        Text("\(label) \(count)건")
                    }
                }
                if let review = model.review {
                    let warning = review.warning
                    if let warning { Text(warning).foregroundStyle(.red) }
                    Button("서버 iOS 기록 \(review.previous.record_count)건을 조회 결과로 교체") {
                        if warning != nil { confirmLoss = true } else { model.sendSnapshot() }
                    }
                    Button("취소") { model.cancelUpload() }
                } else {
                    Button("전송 전 서버 기록과 비교") { model.prepareUpload() }
                }
            }
        }
    }

    private func trend(_ week: Summary) -> some View {
        VStack(alignment: .leading) {
            Chart {
                ForEach(week.days) { day in
                    if let report = day.report {
                        BarMark(x: .value("요일", day.weekday), y: .value("점수", report.stress))
                            .position(by: .value("항목", "스트레스")).foregroundStyle(ocean)
                        BarMark(x: .value("요일", day.weekday), y: .value("점수", report.fatigue))
                            .position(by: .value("항목", "피로")).foregroundStyle(plum)
                    }
                }
            }.chartXScale(domain: week.days.map(\.weekday)).chartYScale(domain: 0...5).frame(height: 150)
            HStack {
                Text("■ 스트레스").foregroundStyle(ocean)
                Text("■ 피로").foregroundStyle(plum)
                Text("빈칸은 미기록")
            }.font(.caption)
            Text("수면은 자정에 나누며, 겹친 구간은 총시간에 한 번만 반영합니다.").font(.caption)
        }
    }

    private func measurements(_ day: DaySummary) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("걸음 \(number(day.steps, "보")) · 심박 \(number(day.heart_mean, " bpm")) (\(day.heart_samples)건)")
            Text("수면 \(number(day.sleep_minutes, "분"))")
        }.monospacedDigit()
    }

    @ViewBuilder private func detail(_ day: DaySummary) -> some View {
        measurements(day)
        Text("Core \(number(day.sleep_stages["3"], "분")) / Deep \(number(day.sleep_stages["4"], "분")) / REM \(number(day.sleep_stages["5"], "분"))").font(.caption)
        if !day.sources.isEmpty {
            let devices = (day.devices ?? ["unknown"]).map { ["watch": "워치", "phone": "휴대폰"][$0] ?? "기기 미확인" }
            Text((devices + day.sources).joined(separator: ", ")).font(.caption).foregroundStyle(.secondary)
        }
        if let report = day.report {
            Text("자가 기록 · 스트레스 \(report.stress)점 · 피로 \(report.fatigue)점").bold()
            if let delta = day.stress_delta {
                Text("조회 기간 중 앞선 응답 \(day.prior_report_days)회 평균 대비 스트레스 \(delta.formatted(.number.sign(strategy: .always())))점")
            } else { Text("조회 기간의 첫 자가 기록") }
        } else { Text("자가 기록 없음") }
        Text("예측 보류 · \(day.prediction_reason)").font(.footnote)
    }

    private func number(_ value: Double?, _ unit: String) -> String {
        guard let value else { return "기록 없음" }
        return value.formatted(.number.precision(.fractionLength(0...1))) + unit
    }

    private func lastSync(_ stamp: String?) -> String {
        guard let stamp else { return "시각 미상" }
        let parser = ISO8601DateFormatter()
        parser.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        return (parser.date(from: stamp) ?? ISO8601DateFormatter().date(from: stamp))?
            .formatted(date: .abbreviated, time: .shortened) ?? stamp
    }
}
