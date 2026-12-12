package org.capstone.lifelog.ui

import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import org.json.JSONObject
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter

private val ink = Color(0xff143a3a)
private val ocean = Color(0xff00695c)
private val plum = Color(0xff7454ad)
private val paper = Color(0xfff4f8f7)
private val rule = Color(0xffd7e7e3)
private val danger = Color(0xffa62828)
private val healthLabels = mapOf("steps" to "걸음", "heart" to "심박", "sleep" to "수면")

@Composable private fun Note(text: String, color: Color = ink, size: Int = 15, bold: Boolean = false) {
    BasicText(text, style = TextStyle(color = color, fontSize = size.sp, lineHeight = (size + 6).sp,
        fontWeight = if (bold) FontWeight.Bold else FontWeight.Normal))
}

@Composable private fun Action(label: String, enabled: Boolean, color: Color = ocean, click: () -> Unit) {
    Box(Modifier.fillMaxWidth().heightIn(min = 48.dp).clickable(enabled = enabled, role = Role.Button, onClick = click),
        contentAlignment = Alignment.CenterStart) {
        Note(label, if (enabled) color else Color.Gray, 16, true)
    }
}

@Composable private fun Field(label: String, value: String, enabled: Boolean, secret: Boolean = false, edit: (String) -> Unit) {
    Note(label)
    BasicTextField(value, edit, Modifier.fillMaxWidth().background(Color.White).border(1.dp, rule)
        .semantics { contentDescription = label }.padding(14.dp), enabled = enabled, singleLine = true,
        textStyle = TextStyle(color = ink, fontSize = 16.sp),
        visualTransformation = if (secret) PasswordVisualTransformation() else VisualTransformation.None)
}

@Composable private fun Divider() { Spacer(Modifier.fillMaxWidth().height(1.dp).background(rule)) }

@Composable private fun Confirm(text: String, cancel: () -> Unit, accept: () -> Unit) {
    Dialog(onDismissRequest = cancel) {
        Column(Modifier.background(Color.White, RoundedCornerShape(16.dp)).padding(22.dp).verticalScroll(rememberScrollState())) {
            Note(text)
            Action("취소", true, click = cancel)
            Action("계속 진행", true, danger, accept)
        }
    }
}

@Composable fun LifelogScreen(model: LifelogViewModel, healthPermissions: Array<String>) {
    val state by model.state.collectAsState()
    var tab by rememberSaveable { mutableIntStateOf(0) }
    val titles = listOf("오늘", "주간 회고", "설정")
    Column(Modifier.fillMaxSize().background(paper).safeDrawingPadding().imePadding()) {
        Column(Modifier.fillMaxWidth().background(ink).padding(horizontal = 20.dp, vertical = 12.dp)) {
            Note(titles[tab], Color.White, 26, true)
            if (state.summary?.optBoolean("synthetic") == true) Note("시연용 합성 자료", Color.White, 13)
            if (state.busy || state.message.isNotEmpty()) Note(if (state.busy) "처리 중…" else state.message, rule, 14)
        }
        key(tab) {
            Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()).padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(9.dp)) {
                when (tab) {
                    0 -> Home(model, state) { tab = 2 }
                    1 -> {
                        Action("주간 회고 불러오기", !state.busy, click = model::loadSummary)
                        state.summary?.let { Week(it) } ?: Note("서버에 연결한 뒤 최근 7일을 불러오세요.")
                    }
                    else -> Settings(model, state, healthPermissions)
                }
            }
        }
        Row(Modifier.fillMaxWidth().background(Color.White)) {
            titles.forEachIndexed { index, title ->
                Box(Modifier.weight(1f).heightIn(min = 56.dp).semantics { selected = tab == index }
                    .clickable(enabled = !state.busy, role = Role.Tab) { tab = index },
                    contentAlignment = Alignment.Center) {
                    Note(title, if (tab == index) ocean else ink, 16, tab == index)
                    if (tab == index) Spacer(Modifier.align(Alignment.TopCenter).height(3.dp).fillMaxWidth().background(ocean))
                }
            }
        }
    }
}

@Composable private fun Home(model: LifelogViewModel, state: LifelogUiState, settings: () -> Unit) {
    val ready = !state.busy
    var loss by remember { mutableStateOf(false) }
    Note("일일 건강 기록", size = 20, bold = true)
    state.summary?.let { summary ->
        val days = summary.getJSONArray("days")
        val day = days.getJSONObject(days.length() - 1)
        Note("${day.getString("day")} · ${summary.getString("timezone")}")
        Measurements(day)
        day.optJSONObject("report")?.let { Note("저장된 스트레스 ${it.getInt("stress")} · 피로 ${it.getInt("fatigue")}") }
        val stamp = if (summary.isNull("snapshot_stored_at")) "시각 미상" else
            Instant.parse(summary.getString("snapshot_stored_at")).atZone(ZoneId.systemDefault())
                .format(DateTimeFormatter.ofPattern("MM.dd HH:mm"))
        Note("마지막 동기화 $stamp", size = 13)
    }
    if (state.token.isEmpty() || state.server == "https://") Action("설정에서 서버 연결하기", ready, click = settings)
    else Action("주간 회고 불러오기", ready, click = model::loadSummary)
    Divider()
    Note("날짜별 자가 기록", size = 20, bold = true)
    Note("1 낮음 / 5 높음 · 연구에는 오전 11시부터 접수된 첫 응답을 사용합니다.", size = 14)
    val pending = state.pending
    if (pending != null) {
        Note("${pending.day} 스트레스 ${pending.stress} · 피로 ${pending.fatigue} 저장 여부를 확인하지 못했습니다.")
        Action("같은 기록 다시 보내기", ready) { model.saveReport() }
        Action("새 응답 작성", ready, click = model::discardPending)
    } else {
        Score("스트레스", state.stress, ready, ocean, model::editStress)
        Score("피로", state.fatigue, ready, plum, model::editFatigue)
        Action("오늘 기록 저장", ready) { model.saveReport() }
        var choosingDay by remember { mutableStateOf(false) }
        Action("이전 날짜에 저장", ready) { choosingDay = true }
        if (choosingDay) Dialog(onDismissRequest = { choosingDay = false }) {
            Column(Modifier.background(Color.White, RoundedCornerShape(16.dp)).padding(22.dp).verticalScroll(rememberScrollState())) {
                Note("스트레스 ${state.stress} · 피로 ${state.fatigue}로 해당 날짜의 점수를 저장하거나 수정합니다.")
                val today = LocalDate.now()
                for (offset in 1L..6L) {
                    val day = today.minusDays(offset)
                    Action("$day 저장", ready) { choosingDay = false; model.saveReport(day) }
                }
                Action("취소", true) { choosingDay = false }
            }
        }
    }
    Divider()
    if (Build.VERSION.SDK_INT >= 34) {
        Action("최근 7일 기기 기록 조회", ready) { model.loadDevice() }
        state.previewCounts?.let { counts ->
            Note("기기 기록 ${counts.values.sum()}건")
            val review = state.review
            Note(healthLabels.entries.joinToString("\n") { (kind, label) ->
                val previous = review?.let { "${it.previous.optInt(kind)}건 → " }.orEmpty()
                val next = counts[kind]?.let { "${it}건" } ?: "조회 제외 (권한 없음)"
                "$label $previous$next"
            })
            if (review == null) Action("전송 전 서버 기록과 비교", ready, click = model::prepareUpload)
            else {
                if (review.warning) Note("조회 결과가 0건이거나 일부 항목이 절반 이하로 줄었습니다.", danger)
                Action("서버 Android 기록을 조회 결과로 교체", ready) {
                    if (review.warning) loss = true else model.upload()
                }
                Action("취소", ready, click = model::cancelUpload)
                if (loss) Confirm("권한과 동기화를 확인하세요. 계속하면 조회 기간 중 누락된 자료가 서버 회고에서 사라집니다.",
                    { loss = false; model.cancelUpload() }, { loss = false; model.upload() })
            }
        }
    } else Note("기기 기록 조회에는 Android 14 이상이 필요합니다.")
}

@Composable private fun Score(label: String, score: Int, enabled: Boolean, color: Color, edit: (Int) -> Unit) {
    Note(label, color, bold = true)
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        for (n in 1..5) Box(Modifier.weight(1f).heightIn(min = 48.dp)
            .background(if (score == n) color else Color.White, RoundedCornerShape(8.dp))
            .semantics { selected = score == n; contentDescription = "$label ${n}점" }
            .clickable(enabled = enabled, role = Role.RadioButton) { edit(n) }, contentAlignment = Alignment.Center) {
            Note("$n", if (score == n) Color.White else color, 17, true)
        }
    }
}

@Composable private fun Measurements(day: JSONObject) {
    fun metric(key: String, unit: String) = if (day.isNull(key)) "기록 없음" else
        day.getDouble(key).toString().removeSuffix(".0") + unit
    Note("걸음 ${metric("steps", "보")} · 심박 ${metric("heart_mean", " bpm")} (${day.getInt("heart_samples")}건)")
    Note("수면 ${metric("sleep_minutes", "분")}")
}

@Composable private fun Week(week: JSONObject) {
    val days = week.getJSONArray("days")
    Note("${days.getJSONObject(0).getString("day")} ~ ${days.getJSONObject(days.length() - 1).getString("day")}")
    Note("건강 기록 ${week.getInt("observed_days")}/7일 · 자가 기록 ${week.getInt("report_days")}/7일", size = 18, bold = true)
    Row(Modifier.fillMaxWidth().background(Color.White).padding(vertical = 12.dp)) {
        for (i in 0 until days.length()) {
            val day = days.getJSONObject(i)
            val report = day.optJSONObject("report")
            Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                Row(Modifier.height(110.dp), verticalAlignment = Alignment.Bottom, horizontalArrangement = Arrangement.spacedBy(3.dp)) {
                    if (report != null) {
                        Spacer(Modifier.width(10.dp).height((report.getInt("stress") * 21).dp).background(ocean))
                        Spacer(Modifier.width(10.dp).height((report.getInt("fatigue") * 21).dp).background(plum))
                    }
                }
                Note(day.getString("weekday"), size = 14)
            }
        }
    }
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Note("■ 스트레스", ocean, 14)
        Note("■ 피로", plum, 14)
        Note("1~5점", size = 14)
    }
    Note("빈칸은 미기록 · ${week.getString("timezone")} 자정 기준", size = 13)
    for (i in days.length()-1 downTo 0) {
        val day = days.getJSONObject(i)
        Divider()
        Note("${day.getString("day")} (${day.getString("weekday")})", size = 18, bold = true)
        Measurements(day)
        day.optJSONArray("devices")?.let { devices ->
            if (devices.length() > 0) Note((0 until devices.length()).joinToString(", ") {
                when (devices.getString(it)) { "watch" -> "워치"; "phone" -> "휴대폰"; else -> "기기 미확인" }
            }, size = 13)
        }
        val report = day.optJSONObject("report")
        if (report != null) {
            Note("자가 기록 · 스트레스 ${report.getInt("stress")}점 · 피로 ${report.getInt("fatigue")}점", bold = true)
            if (day.isNull("stress_delta")) Note("조회 기간의 첫 자가 기록")
            else Note("조회 기간 중 앞선 응답 ${day.getInt("prior_report_days")}회 평균 대비 스트레스 " +
                "%+.1f점".format(day.getDouble("stress_delta")), ocean)
        } else Note("자가 기록 없음")
        Note("예측 보류 · ${day.getString("prediction_reason")}", size = 14)
    }
}

@Composable private fun Settings(
    model: LifelogViewModel,
    state: LifelogUiState,
    healthPermissions: Array<String>
) {
    var deleting by remember { mutableStateOf(false) }
    val permissionRequest = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
        model.permissionsResult()
    }
    Note("앱을 다시 열면 같은 서버 주소와 토큰을 입력해 저장된 초안과 회고를 복원하세요.", size = 14)
    Field("서버 주소", state.server, !state.busy, edit = model::editServer)
    Field("서버 인증 토큰", state.token, !state.busy, true, model::editToken)
    Action("주간 회고 불러오기", !state.busy, click = model::loadSummary)
    Divider()
    if (Build.VERSION.SDK_INT >= 34) Action("건강 데이터 읽기 권한 요청", !state.busy) {
        permissionRequest.launch(healthPermissions)
    }
    Action("서버의 모든 기록 삭제", !state.busy, danger) { deleting = true }
    if (deleting) Confirm("모든 플랫폼에서 내 서버 기록을 삭제할까요?\n" +
        "센서·자가 기록과 분석 결과, 이 앱의 미전송 초안과 저장된 회고가 삭제됩니다. Health Connect 원본은 남습니다.",
        { deleting = false }, { deleting = false; model.deleteData() })
}
