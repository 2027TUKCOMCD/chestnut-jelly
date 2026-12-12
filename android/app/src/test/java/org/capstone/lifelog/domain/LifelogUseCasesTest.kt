package org.capstone.lifelog.domain

import kotlinx.coroutines.test.runTest
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import java.io.File
import java.time.LocalDate
import java.util.UUID

class LifelogUseCasesTest {
    private val server = "https://example.invalid:8443"
    private val token = UUID.randomUUID().toString()

    private class MemoryStore : LocalDraftStore {
        var pending: Submission? = null
        var scores: DraftScores? = null
        var summary: JSONObject? = null
        override var owner: String? = null

        override fun loadPending(): Submission? = pending
        override fun savePending(submission: Submission) { pending = submission }
        override fun clearPending() { pending = null }
        override fun loadDraftScores(): DraftScores? = scores
        override fun saveDraftScores(fatigue: Int, stress: Int) { scores = DraftScores(fatigue, stress) }
        override fun clearDraftScores() { scores = null }
        override fun loadSummary(): JSONObject? = summary
        override fun saveSummary(summary: JSONObject) { this.summary = summary }
        override fun clearSummary() { summary = null }
        override fun reset(owner: String?) {
            this.owner = owner
            pending = null
            scores = null
            summary = null
        }
    }

    @Test fun connectionConfigNormalizesAndHashesOwner() {
        val a = ConnectionConfig(" https://example.invalid:8443/ ", token)
        val b = ConnectionConfig("https://example.invalid:8443", token)
        assertEquals(a.ownerKey, b.ownerKey)
        assertNull(ConnectionConfig.parseOrNull("http://example.invalid:8443", token))
        assertNull(ConnectionConfig.parseOrNull(server, "short"))
    }

    @Test fun useCasesWorkDirectlyWithDomainPorts() = runTest {
        val store = MemoryStore()
        var savedSubmission: Submission? = null
        val gateway = object : LifelogGateway {
            override suspend fun fetchSummaryCounts(connection: ConnectionConfig) = JSONObject().put("steps", 1)
            override suspend fun fetchWeeklyReport(connection: ConnectionConfig): JSONObject {
                val day = JSONObject()
                    .put("day", "2026-12-21").put("weekday", "월")
                    .put("steps", 100.0).put("heart_mean", JSONObject.NULL)
                    .put("heart_samples", 0).put("sleep_minutes", JSONObject.NULL)
                    .put("sleep_stages", JSONObject()).put("sources", JSONArray())
                    .put("report", JSONObject.NULL).put("stress_delta", JSONObject.NULL)
                    .put("prior_report_days", 0).put("prediction_reason", "대기 중")
                return JSONObject()
                    .put("snapshot_stored_at", JSONObject.NULL).put("synthetic", false)
                    .put("timezone", "Asia/Seoul").put("observed_days", 1)
                    .put("record_count", 1).put("report_days", 0)
                    .put("days", JSONArray().apply { repeat(7) { put(day) } })
            }
            override suspend fun replaceSnapshot(connection: ConnectionConfig, snapshot: JSONObject) = Unit
            override suspend fun saveReport(connection: ConnectionConfig, submission: Submission) {
                savedSubmission = submission
            }
            override suspend fun deleteData(connection: ConnectionConfig) = Unit
        }
        val health = object : HealthDataSource {
            override fun readableKinds() = setOf("steps")
            override suspend fun readSnapshot() = DeviceSnapshot(
                JSONObject().put("records", JSONArray().put(JSONObject().put("kind", "steps"))),
                setOf("steps")
            )
        }

        val useCases = LifelogUseCases(store, gateway, health)
        assertEquals(1, useCases.readableHealthKindCount())
        val config = ConnectionConfig(server, token)
        val preview = useCases.loadDeviceSnapshot()
        assertEquals(mapOf("steps" to 1), preview.counts)
        assertFalse(useCases.prepareUpload(config, preview.counts).warning)

        var createdPending: Submission? = null
        val outcome = useCases.saveReport(
            config, config.ownerKey, null, LocalDate.parse("2026-12-21"), 2, 4
        ) { createdPending = it }
        assertEquals(createdPending, savedSubmission)
        assertNull(store.loadPending())
        assertNotNull(outcome.summary)
    }

    @Test fun cleanArchitectureBoundariesAreRespected() {
        val base = listOf(
            File("src/main/java/org/capstone/lifelog"),
            File("app/src/main/java/org/capstone/lifelog")
        ).firstOrNull { it.isDirectory }
        assertNotNull("Android source root not found", base)
        val rules = mapOf(
            "domain" to listOf(
                "android.",
                "androidx.",
                "org.capstone.lifelog.data.",
                "org.capstone.lifelog.ui."
            ),
            "ui" to listOf("org.capstone.lifelog.data.", "android.health.connect."),
            "data" to listOf("org.capstone.lifelog.ui.", "androidx.compose.")
        )
        for ((layer, forbidden) in rules) {
            val files = File(base!!, layer).listFiles { f -> f.extension == "kt" }?.toList().orEmpty()
            assertTrue("Expected Kotlin files in $layer", files.isNotEmpty())
            for (file in files) {
                val imports = file.readLines().map { it.trim() }.filter { it.startsWith("import ") }
                for (line in imports) {
                    val target = line.removePrefix("import ").trim()
                    for (prefix in forbidden) {
                        assertFalse(
                            "${file.name} violates $layer boundary by importing $target",
                            target.startsWith(prefix)
                        )
                    }
                }
            }
        }
    }
}
