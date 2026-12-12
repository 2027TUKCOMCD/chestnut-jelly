package org.capstone.lifelog.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.capstone.lifelog.domain.ConnectionConfig
import org.capstone.lifelog.domain.LifelogGateway
import org.capstone.lifelog.domain.Submission
import org.json.JSONObject
import javax.net.ssl.HttpsURLConnection

class LifelogApi(server: String, private val token: String) {
    private val config = ConnectionConfig(server, token)
    private val base = config.base

    val owner: String get() = config.ownerKey

    fun perform(relation: String, day: String? = null, body: JSONObject? = null): JSONObject {
        val (method, path) = when (relation) {
            "summary" -> "GET" to "summary"
            "weekly-report" -> "GET" to "weekly-report"
            "replace-snapshot" -> "PUT" to "snapshot"
            "save-report" -> {
                require(day != null && day.matches(Regex("\\d{4}-\\d{2}-\\d{2}"))) { "저장할 날짜 형식이 올바르지 않습니다." }
                "PUT" to "reports/$day"
            }
            "delete-data" -> "DELETE" to "data"
            else -> error("지원하지 않는 요청입니다.")
        }
        return request(path, method, body)
    }

    private fun request(
        path: String,
        method: String,
        body: JSONObject? = null,
        traceId: String = TraceContext.newTraceId()
    ): JSONObject {
        val connection = base.resolve(path).toURL().openConnection() as HttpsURLConnection
        try {
            connection.instanceFollowRedirects = false
            connection.setRequestProperty("X-Platform", "android")
            connection.setRequestProperty("X-Timezone", java.time.ZoneId.systemDefault().id)
            connection.setRequestProperty("traceparent", TraceContext.traceparent(traceId))
            connection.requestMethod = method
            connection.connectTimeout = 15000
            connection.readTimeout = 30000
            connection.setRequestProperty("Authorization", "Bearer $token")
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(body.toString().toByteArray()) }
            }
            check(connection.responseCode in 200..299) { "서버 오류 ${connection.responseCode}" }
            return JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
        } finally {
            connection.disconnect()
        }
    }
}

class LifelogApiGateway : LifelogGateway {
    private suspend fun perform(
        connection: ConnectionConfig,
        relation: String,
        day: String? = null,
        body: JSONObject? = null
    ): JSONObject = withContext(Dispatchers.IO) {
        LifelogApi(connection.server, connection.token).perform(relation, day, body)
    }

    override suspend fun fetchSummaryCounts(connection: ConnectionConfig): JSONObject =
        perform(connection, "summary").getJSONObject("counts")

    override suspend fun fetchWeeklyReport(connection: ConnectionConfig): JSONObject =
        perform(connection, "weekly-report")

    override suspend fun replaceSnapshot(connection: ConnectionConfig, snapshot: JSONObject) {
        perform(connection, "replace-snapshot", body = snapshot)
    }

    override suspend fun saveReport(connection: ConnectionConfig, submission: Submission) {
        val body = JSONObject()
            .put("submission_id", submission.id)
            .put("fatigue", submission.fatigue)
            .put("stress", submission.stress)
        perform(connection, "save-report", day = submission.day, body = body)
    }

    override suspend fun deleteData(connection: ConnectionConfig) {
        perform(connection, "delete-data")
    }
}
