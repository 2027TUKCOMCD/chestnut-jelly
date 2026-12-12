package org.capstone.lifelog.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import org.capstone.lifelog.domain.ConnectionConfig
import org.capstone.lifelog.domain.LifelogUseCases
import org.capstone.lifelog.domain.Submission
import org.capstone.lifelog.domain.UploadOutcome
import org.capstone.lifelog.domain.UploadReview
import org.json.JSONObject
import java.time.LocalDate

data class LifelogUiState(
    val server: String = "https://",
    val token: String = "",
    val fatigue: Int = 3,
    val stress: Int = 3,
    val busy: Boolean = false,
    val message: String = "",
    val previewCounts: Map<String, Int>? = null,
    val pending: Submission? = null,
    val review: UploadReview? = null,
    val summary: JSONObject? = null
)

class LifelogViewModel(
    private val useCases: LifelogUseCases
) : ViewModel() {
    private val mutable = MutableStateFlow(LifelogUiState())
    val state = mutable.asStateFlow()
    private val current get() = mutable.value
    private var snapshot: JSONObject? = null
    private var owner: String? = null

    private fun connection(): ConnectionConfig = ConnectionConfig(current.server, current.token)

    private fun changeConnection(server: String, token: String) {
        if (current.busy || (server == current.server && token == current.token)) return
        snapshot = null
        val result = useCases.switchConnection(owner, server, token)
        owner = result.owner
        val empty = LifelogUiState(server = server, token = token)
        mutable.value = if (result.restored) {
            empty.copy(
                fatigue = result.fatigue,
                stress = result.stress,
                pending = result.pending,
                summary = result.summary,
                message = result.message
            )
        } else {
            empty
        }
    }

    fun editServer(value: String) = changeConnection(value, current.token)
    fun editToken(value: String) = changeConnection(current.server, value)

    fun editFatigue(value: Int) {
        val clamped = value.coerceIn(1, 5)
        mutable.value = current.copy(fatigue = clamped)
        useCases.saveDraftScores(owner, current.pending != null, current.fatigue, current.stress)
    }

    fun editStress(value: Int) {
        val clamped = value.coerceIn(1, 5)
        mutable.value = current.copy(stress = clamped)
        useCases.saveDraftScores(owner, current.pending != null, current.fatigue, current.stress)
    }

    fun permissionsResult(granted: Int = useCases.readableHealthKindCount()) {
        mutable.value = current.copy(
            message = if (granted > 0) "허용한 ${granted}개 항목만 조회합니다."
            else "Health Connect 설정에서 읽기 권한을 허용하세요."
        )
    }

    private fun run(task: suspend () -> String) {
        if (current.busy) return
        mutable.value = current.copy(busy = true)
        viewModelScope.launch {
            try {
                val message = task()
                mutable.value = current.copy(message = message)
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                mutable.value = current.copy(message = e.localizedMessage ?: "작업 실패")
            } finally {
                mutable.value = current.copy(busy = false)
            }
        }
    }

    fun loadSummary() = run {
        val outcome = useCases.refreshSummary(connection(), owner)
        mutable.value = current.copy(summary = outcome.summary)
        outcome.message
    }

    fun loadDevice() = run {
        snapshot = null
        mutable.value = current.copy(previewCounts = null, review = null)
        val result = useCases.loadDeviceSnapshot()
        snapshot = result.snapshot
        mutable.value = current.copy(previewCounts = result.counts)
        result.message
    }

    fun prepareUpload() = run {
        val next = requireNotNull(current.previewCounts)
        mutable.value = current.copy(review = useCases.prepareUpload(connection(), next))
        "전송 전 항목별 건수를 확인하세요."
    }

    fun cancelUpload() {
        mutable.value = current.copy(review = null)
    }

    fun upload() = run {
        checkNotNull(current.review)
        cancelUpload()
        val data = requireNotNull(snapshot)
        when (val outcome = useCases.uploadSnapshot(connection(), owner, data, current.previewCounts?.keys)) {
            is UploadOutcome.PermissionChanged -> {
                snapshot = null
                mutable.value = current.copy(previewCounts = null)
                outcome.message
            }
            is UploadOutcome.Completed -> {
                snapshot = null
                mutable.value = current.copy(previewCounts = null, summary = outcome.refresh.summary)
                outcome.refresh.message
            }
        }
    }

    fun discardPending() {
        useCases.discardPending()
        mutable.value = current.copy(pending = null)
    }

    fun saveReport(day: LocalDate = LocalDate.now()) = run {
        val outcome = useCases.saveReport(
            connection = connection(),
            owner = owner,
            existingPending = current.pending,
            day = day,
            fatigue = current.fatigue,
            stress = current.stress,
            onPendingCreated = { report -> mutable.value = current.copy(pending = report) }
        )
        mutable.value = current.copy(pending = null, summary = outcome.summary)
        outcome.message
    }

    fun deleteData() = run {
        useCases.deleteAllData(connection(), owner)
        snapshot = null
        mutable.value = LifelogUiState(server = current.server, token = current.token, busy = true)
        "서버 기록 삭제 완료"
    }
}
