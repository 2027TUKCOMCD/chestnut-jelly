package org.capstone.lifelog.ui

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import org.capstone.lifelog.data.LifelogApi
import org.capstone.lifelog.data.LocalDraftCodec
import org.capstone.lifelog.data.addSnapshotRecord
import org.capstone.lifelog.data.readableKinds
import org.capstone.lifelog.domain.ConnectionConfig
import org.capstone.lifelog.domain.DeviceSnapshot
import org.capstone.lifelog.domain.DraftScores
import org.capstone.lifelog.domain.HealthDataSource
import org.capstone.lifelog.domain.LifelogGateway
import org.capstone.lifelog.domain.LifelogUseCases
import org.capstone.lifelog.domain.LocalDraftStore
import org.capstone.lifelog.domain.Submission
import org.capstone.lifelog.domain.compareCounts
import org.json.JSONArray
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test

private class FakeLocalDraftStore : LocalDraftStore {
    private var pendingRaw: String? = null
    private var scoresRaw: String? = null
    private var summaryRaw: String? = null
    override var owner: String? = null

    override fun loadPending(): Submission? = LocalDraftCodec.decodePending(pendingRaw)
    override fun savePending(submission: Submission) { pendingRaw = LocalDraftCodec.encodePending(submission) }
    override fun clearPending() { pendingRaw = null }

    override fun loadDraftScores(): DraftScores? = LocalDraftCodec.decodeDraftScores(scoresRaw)
    override fun saveDraftScores(fatigue: Int, stress: Int) {
        scoresRaw = LocalDraftCodec.encodeDraftScores(fatigue, stress)
    }
    override fun clearDraftScores() { scoresRaw = null }

    override fun loadSummary(): JSONObject? = LocalDraftCodec.decodeSummary(summaryRaw)
    override fun saveSummary(summary: JSONObject) { summaryRaw = LocalDraftCodec.encodeSummary(summary) }
    override fun clearSummary() { summaryRaw = null }

    override fun reset(owner: String?) {
        this.owner = owner
        pendingRaw = null
        scoresRaw = null
        summaryRaw = null
    }
}

private class FakeHealthDataSource(
    private val readBlock: suspend () -> Pair<JSONObject, Set<String>> = {
        JSONObject().put("records", JSONArray()) to emptySet()
    },
    private val allowedBlock: () -> Set<String> = { emptySet() }
) : HealthDataSource {
    override fun readableKinds(): Set<String> = allowedBlock()
    override suspend fun readSnapshot(): DeviceSnapshot {
        val (payload, allowed) = readBlock()
        return DeviceSnapshot(payload, allowed)
    }
}

private class FakeLifelogGateway(
    private val request: suspend (String, String, String, String?, JSONObject?) -> JSONObject
) : LifelogGateway {
    override suspend fun fetchSummaryCounts(connection: ConnectionConfig): JSONObject =
        request(connection.server, connection.token, "summary", null, null).getJSONObject("counts")

    override suspend fun fetchWeeklyReport(connection: ConnectionConfig): JSONObject =
        request(connection.server, connection.token, "weekly-report", null, null)

    override suspend fun replaceSnapshot(connection: ConnectionConfig, snapshot: JSONObject) {
        request(connection.server, connection.token, "replace-snapshot", null, snapshot)
    }

    override suspend fun saveReport(connection: ConnectionConfig, submission: Submission) {
        val body = JSONObject()
            .put("submission_id", submission.id)
            .put("fatigue", submission.fatigue)
            .put("stress", submission.stress)
        request(connection.server, connection.token, "save-report", submission.day, body)
    }

    override suspend fun deleteData(connection: ConnectionConfig) {
        request(connection.server, connection.token, "delete-data", null, null)
    }
}

@OptIn(ExperimentalCoroutinesApi::class)
class LifelogViewModelTest {
    @Before fun main() = Dispatchers.setMain(UnconfinedTestDispatcher())
    @After fun reset() = Dispatchers.resetMain()

    private val server = "https://example.invalid:8443"
    private val token = java.util.UUID.randomUUID().toString()

    private fun makeModel(
        store: LocalDraftStore = FakeLocalDraftStore(),
        healthSource: HealthDataSource = FakeHealthDataSource(),
        request: suspend (String, String, String, String?, JSONObject?) -> JSONObject = { _, _, _, _, _ -> JSONObject() }
    ): LifelogViewModel = LifelogViewModel(
        LifelogUseCases(store, FakeLifelogGateway(request), healthSource)
    )

    @Test fun serverRequiresHttpsIncludingLoopback() {
        for (host in listOf("localhost", "127.0.0.1", "[::1]", "192.168.0.10")) {
            assertThrows(IllegalArgumentException::class.java) { LifelogApi("http://$host:8443", token) }
            LifelogApi("https://$host:8443", token)
        }
    }

    private fun LifelogViewModel.connect() {
        editServer(server)
        editToken(token)
    }

    private fun sampleWeeklyReport(observedDays: Int = 3): JSONObject {
        val day = JSONObject()
            .put("day", "2026-12-21")
            .put("weekday", "월")
            .put("steps", 4500.0)
            .put("heart_mean", 68.0)
            .put("heart_samples", 12)
            .put("sleep_minutes", 420.0)
            .put("sleep_stages", JSONObject())
            .put("sources", JSONArray().put("watch"))
            .put("report", JSONObject.NULL)
            .put("stress_delta", JSONObject.NULL)
            .put("prior_report_days", 0)
            .put("prediction_reason", "오전 11시에 동기화 기록을 기준으로 확인합니다.")
        return JSONObject()
            .put("snapshot_stored_at", "2026-12-21T02:00:00Z")
            .put("synthetic", false)
            .put("timezone", "Asia/Seoul")
            .put("observed_days", observedDays)
            .put("record_count", 12)
            .put("report_days", 1)
            .put("days", JSONArray().apply { repeat(7) { put(day) } })
    }

    @Test fun onlyGrantedHealthKindsAreRead() {
        assertEquals(setOf("steps"), readableKinds { it == "android.permission.health.READ_STEPS" })
        assertEquals(setOf("heart", "sleep"), readableKinds { !it.endsWith("READ_STEPS") })
        assertTrue(readableKinds { false }.isEmpty())
    }

    @Test fun retryPreservesSubmissionAndSuccessClearsItEvenWhenRefreshFails() {
        val ids = mutableListOf<String>()
        val days = mutableListOf<String?>()
        val scores = mutableListOf<Pair<Int, Int>>()
        val model = makeModel { _, _, action, day, body ->
            if (action == "weekly-report") error("refresh failed")
            days.add(day)
            ids.add(body!!.getString("submission_id"))
            scores.add(body.getInt("fatigue") to body.getInt("stress"))
            if (ids.size == 1) error("lost response")
            JSONObject()
        }
        model.connect()
        val selected = java.time.LocalDate.parse("2026-12-21")
        model.editFatigue(1)
        model.editStress(5)
        model.saveReport(selected)
        assertNotNull(model.state.value.pending)
        model.saveReport()
        assertEquals(ids[0], ids[1])
        assertEquals(listOf("2026-12-21", "2026-12-21"), days)
        assertNull(model.state.value.pending)
        assertTrue(model.state.value.message.contains("저장 완료"))
        model.editFatigue(5)
        model.editStress(1)
        model.saveReport(selected)
        assertNotEquals(ids[1], ids[2])
        assertEquals(selected.toString(), days[2])
        assertEquals(listOf(1 to 5, 1 to 5, 5 to 1), scores)
    }

    @Test fun unscopedDataIsNotAdoptedByFirstAccount() {
        val store = FakeLocalDraftStore()
        store.savePending(Submission("2026-12-21", 2, 1))
        store.saveSummary(sampleWeeklyReport())
        val model = makeModel(store)
        model.connect()
        assertNull(model.state.value.pending)
        assertNull(model.state.value.summary)
        model.editStress(4)
        assertNull(store.loadPending())
        assertNull(store.loadSummary())
    }

    @Test fun switchingOwnerClearsPendingAndPersistedState() {
        val store = FakeLocalDraftStore()
        val model = makeModel(store) { _, _, action, _, _ ->
            if (action == "weekly-report") sampleWeeklyReport() else error("offline")
        }
        model.connect()
        model.loadSummary()
        model.editFatigue(5)
        model.editStress(1)
        assertNotNull(store.loadDraftScores())
        model.saveReport()
        assertNotNull(store.loadPending())
        assertNotNull(store.loadSummary())
        assertNull(store.loadDraftScores())

        model.editToken(java.util.UUID.randomUUID().toString())
        assertNull(model.state.value.pending)
        assertNull(model.state.value.summary)
        assertNull(store.loadPending())
        assertNull(store.loadSummary())
        assertNull(store.loadDraftScores())
        assertNull(store.owner)

        // Changing server also wipes persisted drafts and cached summary.
        model.loadSummary()
        model.editFatigue(4)
        assertNotNull(store.loadDraftScores())
        model.saveReport()
        model.editServer("https://other.local:8443")
        assertNull(store.loadPending())
        assertNull(store.loadSummary())
        assertNull(store.loadDraftScores())
        assertNull(store.owner)

        // Also clears unsubmitted draft_scores when switching server without pending.
        model.editFatigue(2)
        assertNotNull(store.loadDraftScores())
        model.editServer("https://third.local:8443")
        assertNull(store.loadDraftScores())
        assertNull(store.owner)
    }

    @Test fun pendingSubmissionAndDraftScoresSurviveProcessRestartAndClearOnSuccess() {
        val store = FakeLocalDraftStore()
        val ids = mutableListOf<String>()
        val firstRun = makeModel(store) { _, _, _, _, body ->
            ids.add(body!!.getString("submission_id"))
            error("network timeout")
        }
        firstRun.connect()
        firstRun.editFatigue(4)
        firstRun.editStress(2)
        firstRun.saveReport()
        val savedPending = requireNotNull(firstRun.state.value.pending)

        // Simulate app process death and restart backed by the same LocalDraftStore.
        val restarted = makeModel(store) { _, _, action, _, body ->
            if (action == "save-report") {
                ids.add(body!!.getString("submission_id"))
                JSONObject().put("saved", true)
            } else {
                sampleWeeklyReport(observedDays = 5)
            }
        }
        assertNull(restarted.state.value.pending)
        restarted.saveReport()
        assertEquals(savedPending, store.loadPending())
        restarted.editServer(server)
        restarted.editToken(token.take(32))
        assertNull(restarted.state.value.pending)
        restarted.editToken(token)
        assertEquals(savedPending, restarted.state.value.pending)
        assertEquals(4, restarted.state.value.fatigue)
        assertEquals(2, restarted.state.value.stress)

        restarted.saveReport()
        assertEquals(ids[0], ids[1])
        assertNull(restarted.state.value.pending)
        assertNull(store.loadPending())
        assertNull(store.loadDraftScores())
        assertEquals(5, store.loadSummary()?.getInt("observed_days"))
    }

    @Test fun cachedSummaryPersistsAcrossRestartAndSurvivesOfflineRefreshFailure() {
        val store = FakeLocalDraftStore()
        val online = makeModel(store) { _, _, action, _, _ ->
            assertEquals("weekly-report", action)
            sampleWeeklyReport(observedDays = 4)
        }
        online.connect()
        online.loadSummary()
        assertEquals(4, online.state.value.summary?.getInt("observed_days"))

        val offlineRestart = makeModel(store) { _, _, _, _, _ -> error("offline") }
        assertNull(offlineRestart.state.value.summary)
        offlineRestart.editToken(token)
        offlineRestart.editServer("https://other.invalid")
        assertNull(offlineRestart.state.value.summary)
        offlineRestart.editServer(server)
        assertEquals(4, offlineRestart.state.value.summary?.getInt("observed_days"))
        offlineRestart.loadSummary()
        assertEquals(4, offlineRestart.state.value.summary?.getInt("observed_days"))
        assertEquals("offline", offlineRestart.state.value.message)
    }

    @Test fun writeSuccessWithRefreshFailureClearsStaleCachedSummary() {
        val store = FakeLocalDraftStore()
        var failRefresh = false
        val model = makeModel(store) { _, _, action, _, _ ->
            if (action == "weekly-report") {
                if (failRefresh) error("refresh timeout")
                sampleWeeklyReport()
            } else {
                JSONObject().put("saved", true)
            }
        }
        model.connect()
        model.loadSummary()
        assertNotNull(store.loadSummary())

        failRefresh = true
        model.saveReport()
        assertNull(model.state.value.summary)
        assertNull(store.loadSummary())
        assertTrue(model.state.value.message.contains("요약 갱신 실패"))
    }

    @Test fun discardPendingAndDeleteDataClearExpectedPersistedEntries() {
        val store = FakeLocalDraftStore()
        var failDelete = true
        val model = makeModel(store) { _, _, action, _, _ ->
            when (action) {
                "weekly-report" -> sampleWeeklyReport()
                "save-report" -> error("offline")
                "delete-data" -> if (failDelete) error("offline") else JSONObject().put("deleted", true)
                else -> JSONObject()
            }
        }
        model.connect()
        model.loadSummary()
        model.saveReport()
        assertNotNull(store.loadPending())
        assertNotNull(store.loadSummary())

        model.discardPending()
        assertNull(model.state.value.pending)
        assertNull(store.loadPending())
        assertNotNull(store.loadSummary())

        model.editFatigue(5)
        model.saveReport()
        val pending = requireNotNull(store.loadPending())
        assertEquals(5, pending.fatigue)
        assertNull(store.loadDraftScores())
        model.deleteData()
        assertEquals("offline", model.state.value.message)
        assertEquals(pending, model.state.value.pending)
        assertEquals(pending, store.loadPending())
        assertNull(store.loadDraftScores())
        assertNotNull(model.state.value.summary)
        assertNotNull(store.loadSummary())

        failDelete = false
        model.deleteData()
        assertNull(model.state.value.pending)
        assertNull(model.state.value.summary)
        assertNull(store.loadPending())
        assertNull(store.loadSummary())
        assertNull(store.loadDraftScores())
    }

    @Test fun localDraftCodecHandlesRoundTripsAndCorruptJsonGracefully() {
        val submission = Submission(day = "2026-12-21", fatigue = 2, stress = 5, id = "abc-123")
        assertEquals(submission, LocalDraftCodec.decodePending(LocalDraftCodec.encodePending(submission)))
        assertNull(LocalDraftCodec.decodePending("{corrupt"))
        assertNull(LocalDraftCodec.decodePending("""{"day":"2026-12-21","fatigue":9,"stress":2,"id":"x"}"""))

        val scoresEncoded = LocalDraftCodec.encodeDraftScores(fatigue = 1, stress = 5)
        assertEquals(DraftScores(1, 5), LocalDraftCodec.decodeDraftScores(scoresEncoded))
        assertNull(LocalDraftCodec.decodeDraftScores("""{"fatigue":0,"stress":3}"""))

        val summary = sampleWeeklyReport()
        assertEquals(
            summary.getInt("observed_days"),
            LocalDraftCodec.decodeSummary(LocalDraftCodec.encodeSummary(summary))?.getInt("observed_days")
        )
        assertNull(LocalDraftCodec.decodeSummary("""{"days":[]}"""))
        assertNull(LocalDraftCodec.decodeSummary("not-json"))
    }

    @Test fun invalidWeeklyReportsNeverReachHomeOrReplaceGoodCache() {
        val store = FakeLocalDraftStore()
        var response = sampleWeeklyReport()
        val model = makeModel(store) { _, _, _, _, _ -> response }
        model.connect()
        model.loadSummary()
        for (broken in listOf(
            JSONObject("""{"days":[{}]}"""),
            sampleWeeklyReport().put("snapshot_stored_at", "bad"),
            sampleWeeklyReport().apply { getJSONArray("days").getJSONObject(0).remove("heart_samples") },
            sampleWeeklyReport().apply { getJSONArray("days").getJSONObject(0).put("report", JSONObject()) }
        )) {
            assertNull(LocalDraftCodec.decodeSummary(broken.toString()))
            response = broken
            model.loadSummary()
            assertEquals(3, model.state.value.summary?.getInt("observed_days"))
            assertEquals(3, store.loadSummary()?.getInt("observed_days"))
        }
        response = sampleWeeklyReport(6)
        model.loadSummary()
        assertEquals(6, store.loadSummary()?.getInt("observed_days"))
    }

    @Test fun cancelWarningKeepsPreviewWithoutReplacingServerRecords() {
        val actions = mutableListOf<String>()
        var nextCount = 0
        val health = FakeHealthDataSource(readBlock = {
            val rows = JSONArray().apply { repeat(nextCount) { put(JSONObject().put("kind", "heart")) } }
            JSONObject().put("records", rows) to setOf("heart")
        })
        val model = makeModel(healthSource = health) { _, _, action, _, body ->
            actions.add(action)
            assertNull(body)
            JSONObject("""{"counts":{"heart":4}}""")
        }
        model.connect()
        for (count in listOf(0, 2)) {
            nextCount = count
            model.loadDevice()
            assertEquals(mapOf("heart" to count), model.state.value.previewCounts)
            if (count == 0) assertTrue(model.state.value.message.contains("동기화"))
            model.prepareUpload()
            assertTrue(model.state.value.review!!.warning)
            model.cancelUpload()
            assertNull(model.state.value.review)
            assertEquals(mapOf("heart" to count), model.state.value.previewCounts)
        }
        assertEquals(listOf("summary", "summary"), actions)
    }

    @Test fun previewSeparatesUnreadKindsFromEmptyOnesAndBlocksChangedPermissions() {
        val actions = mutableListOf<String>()
        val health = FakeHealthDataSource(
            readBlock = {
                val rows = JSONArray().put(JSONObject().put("kind", "heart"))
                JSONObject().put("records", rows) to setOf("heart", "sleep")
            },
            allowedBlock = { setOf("heart") }
        )
        val model = makeModel(healthSource = health) { _, _, action, _, _ ->
            actions.add(action)
            JSONObject("""{"counts":{"steps":1}}""")
        }
        model.connect()
        model.loadDevice()
        assertEquals(mapOf("heart" to 1, "sleep" to 0), model.state.value.previewCounts)
        assertTrue(actions.isEmpty())
        model.prepareUpload()
        assertTrue(model.state.value.review!!.warning)
        model.upload()
        assertNull(model.state.value.previewCounts)
        assertNull(model.state.value.review)
        assertTrue(model.state.value.message.contains("다시 조회"))
        assertEquals(listOf("summary"), actions)
    }

    @Test fun unchangedPermissionsAllowOnlyTheReviewedSnapshot() {
        val rows = JSONArray().put(JSONObject().put("kind", "steps").put("value", 0))
        val snapshot = JSONObject().put("records", rows)
        val actions = mutableListOf<String>()
        val health = FakeHealthDataSource(
            readBlock = { snapshot to setOf("steps") },
            allowedBlock = { setOf("steps") }
        )
        val model = makeModel(healthSource = health) { _, _, action, _, body ->
            actions.add(action)
            when (action) {
                "summary" -> JSONObject("""{"counts":{}}""")
                "replace-snapshot" -> {
                    assertSame(snapshot, body)
                    JSONObject()
                }
                else -> sampleWeeklyReport()
            }
        }
        model.connect()
        model.loadDevice()
        model.prepareUpload()
        assertEquals(listOf("summary"), actions)
        model.upload()
        assertEquals(listOf("summary", "replace-snapshot", "weekly-report"), actions)
        assertNull(model.state.value.previewCounts)
        assertNull(model.state.value.review)
    }

    @Test fun deniedReloadClearsPreviousPreviewWithoutContactingServer() {
        var allowed = setOf("steps")
        val health = FakeHealthDataSource(readBlock = {
            val rows = if (allowed.isEmpty()) JSONArray()
            else JSONArray().put(JSONObject().put("kind", "steps").put("value", 0))
            JSONObject().put("records", rows) to allowed
        })
        val model = makeModel(healthSource = health) { _, _, _, _, _ ->
            throw AssertionError("Device preview must be local")
        }
        model.loadDevice()
        assertEquals(mapOf("steps" to 1), model.state.value.previewCounts)
        allowed = emptySet()
        model.loadDevice()
        assertNull(model.state.value.previewCounts)
        assertTrue(model.state.value.message.contains("권한"))
    }

    @Test fun oversizedReloadClearsPreviewAndReview() {
        var count = 50_000
        val heart = JSONObject().put("kind", "heart")
        val health = FakeHealthDataSource(readBlock = {
            val rows = JSONArray().apply { repeat(count) { addSnapshotRecord(heart) } }
            JSONObject().put("records", rows) to setOf("heart")
        })
        val model = makeModel(healthSource = health) { _, _, action, _, _ ->
            assertEquals("summary", action)
            JSONObject("""{"counts":{}}""")
        }
        model.connect()
        model.loadDevice()
        assertEquals(mapOf("heart" to 50_000), model.state.value.previewCounts)
        model.prepareUpload()
        assertNotNull(model.state.value.review)
        count = 50_001
        model.loadDevice()
        assertNull(model.state.value.previewCounts)
        assertNull(model.state.value.review)
        assertTrue(model.state.value.message.contains("한도"))
    }

    @Test fun uploadPolicyMatchesSnapshotContract() {
        assertTrue(compareCounts(JSONObject(), emptyMap()).warning)
        assertTrue(compareCounts(JSONObject().put("heart", 7).put("steps", 1), mapOf("heart" to 0, "steps" to 0)).warning)
        for ((before, after, expected) in listOf(Triple(6, 3, true), Triple(5, 2, true), Triple(5, 3, false), Triple(0, 1, false))) {
            assertEquals(expected, compareCounts(JSONObject().put("sleep", before).put("heart", 0), mapOf("sleep" to after)).warning)
        }
        assertTrue(compareCounts(JSONObject().put("heart", 1).put("steps", 1), mapOf("heart" to 100)).warning)
    }

    @Test fun warnIfOneStreamDisappearsEvenWhenTotalsGrow() {
        val previous = JSONObject().put("heart", 6).put("steps", 2)
        assertTrue(compareCounts(previous, emptyMap()).warning)
        assertTrue(compareCounts(previous, mapOf("heart" to 40)).warning)
        assertTrue(compareCounts(previous, mapOf("heart" to 3, "steps" to 2)).warning)
        assertFalse(compareCounts(previous, mapOf("heart" to 4, "steps" to 2)).warning)
    }
}
