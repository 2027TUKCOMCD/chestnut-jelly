package org.capstone.lifelog.domain

import org.json.JSONObject
import java.net.URI
import java.security.MessageDigest
import java.time.Instant
import java.time.LocalDate
import java.util.Base64
import java.util.UUID

const val SNAPSHOT_RECORD_LIMIT = 50_000

data class ConnectionConfig(val server: String, val token: String) {
    val base: URI = URI(server.trim().trimEnd('/') + "/")

    init {
        require(
            base.scheme == "https" &&
                base.host != null &&
                base.userInfo == null &&
                base.query == null &&
                base.fragment == null
        ) { "HTTPS 서버 주소를 확인하세요." }
        require(token.length >= 32) { "32자 이상의 서버 토큰을 입력하세요." }
    }

    val ownerKey: String
        get() = Base64.getEncoder().encodeToString(
            MessageDigest.getInstance("SHA-256").digest("$base\u0000$token".toByteArray())
        )

    companion object {
        fun parseOrNull(server: String, token: String): ConnectionConfig? =
            runCatching { ConnectionConfig(server, token) }.getOrNull()
    }
}

data class Submission(
    val day: String,
    val fatigue: Int,
    val stress: Int,
    val id: String = UUID.randomUUID().toString()
)

data class DraftScores(val fatigue: Int, val stress: Int)

data class UploadReview(val previous: JSONObject, val warning: Boolean)

data class DeviceSnapshot(val payload: JSONObject, val allowedKinds: Set<String>)

fun compareCounts(previous: JSONObject, next: Map<String, Int>): UploadReview {
    val empty = next.values.all { it <= 0 }
    val reduced = previous.keys().asSequence().any { kind ->
        val before = previous.optInt(kind)
        before > 0 && next.getOrDefault(kind, 0) <= before / 2
    }
    return UploadReview(previous, empty || reduced)
}

fun countSnapshotRecords(snapshot: DeviceSnapshot): Map<String, Int> {
    require(snapshot.allowedKinds.isNotEmpty()) { "Health Connect 설정에서 읽기 권한을 허용하세요." }
    val records = snapshot.payload.getJSONArray("records")
    val counts = snapshot.allowedKinds.associateWith { 0 }.toMutableMap()
    for (i in 0 until records.length()) {
        val kind = records.getJSONObject(i).getString("kind")
        counts[kind] = counts.getValue(kind) + 1
    }
    return counts
}

fun validateWeeklySummary(week: JSONObject): JSONObject {
    require(week.get("timezone") is String)
    require(week.getInt("observed_days") in 0..7 && week.getInt("report_days") in 0..7)
    if (!week.isNull("snapshot_stored_at")) Instant.parse(week.getString("snapshot_stored_at"))
    val days = week.getJSONArray("days")
    require(days.length() == 7)
    for (i in 0 until days.length()) {
        val day = days.getJSONObject(i)
        LocalDate.parse(day.getString("day"))
        require(day.get("weekday") is String && day.get("prediction_reason") is String)
        require(day.getInt("heart_samples") >= 0 && day.getInt("prior_report_days") in 0..6)
        for (key in listOf("steps", "heart_mean", "sleep_minutes", "stress_delta")) {
            require(day.has(key) && (day.isNull(key) || day.get(key) is Number))
        }
        if (!day.isNull("report")) {
            val scores = day.getJSONObject("report")
            require(scores.getInt("stress") in 1..5 && scores.getInt("fatigue") in 1..5)
        }
        day.optJSONArray("devices")?.let { devices ->
            for (j in 0 until devices.length()) require(devices.get(j) is String)
        }
    }
    return week
}
