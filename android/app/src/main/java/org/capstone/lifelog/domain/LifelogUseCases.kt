package org.capstone.lifelog.domain

import org.json.JSONObject
import java.time.LocalDate
import kotlin.coroutines.cancellation.CancellationException

data class ConnectionSwitchResult(
    val owner: String?,
    val restored: Boolean,
    val fatigue: Int = 3,
    val stress: Int = 3,
    val pending: Submission? = null,
    val summary: JSONObject? = null,
    val message: String = ""
)

data class RefreshOutcome(
    val summary: JSONObject?,
    val message: String
)

data class DeviceLoadResult(
    val snapshot: JSONObject,
    val counts: Map<String, Int>,
    val message: String
)

sealed interface UploadOutcome {
    data class PermissionChanged(val message: String) : UploadOutcome
    data class Completed(val refresh: RefreshOutcome) : UploadOutcome
}

class LifelogUseCases(
    private val store: LocalDraftStore,
    private val gateway: LifelogGateway,
    private val healthSource: HealthDataSource
) {
    fun switchConnection(previousOwner: String?, server: String, token: String): ConnectionSwitchResult {
        val next = ConnectionConfig.parseOrNull(server, token)?.ownerKey
        if (previousOwner != null && previousOwner == store.owner && previousOwner != next) {
            store.reset()
        }
        return if (next != null && next == store.owner) {
            val pending = store.loadPending()
            val scores = store.loadDraftScores()
            ConnectionSwitchResult(
                owner = next,
                restored = true,
                fatigue = pending?.fatigue ?: scores?.fatigue ?: 3,
                stress = pending?.stress ?: scores?.stress ?: 3,
                pending = pending,
                summary = store.loadSummary(),
                message = "같은 계정의 기기 저장 기록을 복원했습니다."
            )
        } else {
            ConnectionSwitchResult(owner = next, restored = false)
        }
    }

    // Do not replace an offline draft while the user is still typing credentials.
    private fun bindStore(owner: String?): String {
        val key = requireNotNull(owner) { "설정에서 HTTPS 서버 주소와 토큰을 확인하세요." }
        if (store.owner != key) store.reset(key)
        return key
    }

    fun saveDraftScores(owner: String?, hasPending: Boolean, fatigue: Int, stress: Int) {
        if (owner == null || hasPending) return
        bindStore(owner)
        store.saveDraftScores(fatigue, stress)
    }

    suspend fun refreshSummary(
        connection: ConnectionConfig,
        owner: String?,
        successMessage: String? = null
    ): RefreshOutcome {
        return try {
            val summary = validateWeeklySummary(gateway.fetchWeeklyReport(connection))
            bindStore(owner)
            store.saveSummary(summary)
            RefreshOutcome(summary = summary, message = successMessage ?: "서버 조회 완료")
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            if (successMessage == null) throw e
            if (owner == store.owner) store.clearSummary()
            RefreshOutcome(
                summary = null,
                message = "$successMessage · 요약 갱신 실패. 서버 요약을 다시 불러오세요."
            )
        }
    }

    fun readableHealthKindCount(): Int = healthSource.readableKinds().size

    suspend fun loadDeviceSnapshot(): DeviceLoadResult {
        val data = healthSource.readSnapshot()
        val counts = countSnapshotRecords(data)
        val message = if (0 in counts.values) {
            "0건인 항목은 Health Connect의 기록과 기기 동기화 상태를 확인하세요."
        } else {
            "허용한 항목만 조회했습니다."
        }
        return DeviceLoadResult(snapshot = data.payload, counts = counts, message = message)
    }

    suspend fun prepareUpload(connection: ConnectionConfig, previewCounts: Map<String, Int>): UploadReview {
        val previous = gateway.fetchSummaryCounts(connection)
        return compareCounts(previous, previewCounts)
    }

    suspend fun uploadSnapshot(
        connection: ConnectionConfig,
        owner: String?,
        snapshot: JSONObject,
        previewKinds: Set<String>?
    ): UploadOutcome {
        if (previewKinds != healthSource.readableKinds()) {
            return UploadOutcome.PermissionChanged("읽기 권한이 바뀌었습니다. 기기 기록을 다시 조회하세요.")
        }
        gateway.replaceSnapshot(connection, snapshot)
        return UploadOutcome.Completed(refreshSummary(connection, owner, "전송 완료"))
    }

    fun discardPending() {
        store.clearPending()
    }

    suspend fun saveReport(
        connection: ConnectionConfig,
        owner: String?,
        existingPending: Submission?,
        day: LocalDate,
        fatigue: Int,
        stress: Int,
        onPendingCreated: (Submission) -> Unit
    ): RefreshOutcome {
        bindStore(owner)
        val report = existingPending ?: Submission(day.toString(), fatigue, stress)
        store.savePending(report)
        store.clearDraftScores()
        onPendingCreated(report)
        gateway.saveReport(connection, report)
        store.clearPending()
        store.clearDraftScores()
        return refreshSummary(connection, owner, "${report.day} 기록 저장 완료")
    }

    suspend fun deleteAllData(connection: ConnectionConfig, owner: String?) {
        gateway.deleteData(connection)
        if (owner == store.owner) store.reset()
    }
}
