package org.capstone.lifelog.domain

import org.json.JSONObject

interface LocalDraftStore {
    fun loadPending(): Submission?
    fun savePending(submission: Submission)
    fun clearPending()

    fun loadDraftScores(): DraftScores?
    fun saveDraftScores(fatigue: Int, stress: Int)
    fun clearDraftScores()

    fun loadSummary(): JSONObject?
    fun saveSummary(summary: JSONObject)
    fun clearSummary()

    val owner: String?
    fun reset(owner: String? = null)
}

interface LifelogGateway {
    suspend fun fetchSummaryCounts(connection: ConnectionConfig): JSONObject
    suspend fun fetchWeeklyReport(connection: ConnectionConfig): JSONObject
    suspend fun replaceSnapshot(connection: ConnectionConfig, snapshot: JSONObject)
    suspend fun saveReport(connection: ConnectionConfig, submission: Submission)
    suspend fun deleteData(connection: ConnectionConfig)
}

interface HealthDataSource {
    fun readableKinds(): Set<String>
    suspend fun readSnapshot(): DeviceSnapshot
}
