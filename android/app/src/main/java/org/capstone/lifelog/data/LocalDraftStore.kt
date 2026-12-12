package org.capstone.lifelog.data

import android.content.Context
import org.capstone.lifelog.domain.DraftScores
import org.capstone.lifelog.domain.LocalDraftStore
import org.capstone.lifelog.domain.Submission
import org.capstone.lifelog.domain.validateWeeklySummary
import org.json.JSONObject

internal object LocalDraftCodec {
    fun encodePending(submission: Submission): String = JSONObject()
        .put("day", submission.day)
        .put("fatigue", submission.fatigue)
        .put("stress", submission.stress)
        .put("id", submission.id)
        .toString()

    fun decodePending(raw: String?): Submission? {
        if (raw.isNullOrBlank()) return null
        return try {
            val json = JSONObject(raw)
            val day = json.optString("day", "")
            val id = json.optString("id", "")
            val fatigue = json.optInt("fatigue", -1)
            val stress = json.optInt("stress", -1)
            if (day.isBlank() || id.isBlank() || fatigue !in 1..5 || stress !in 1..5) null
            else Submission(day = day, fatigue = fatigue, stress = stress, id = id)
        } catch (_: Exception) {
            null
        }
    }

    fun encodeDraftScores(fatigue: Int, stress: Int): String = JSONObject()
        .put("fatigue", fatigue.coerceIn(1, 5))
        .put("stress", stress.coerceIn(1, 5))
        .toString()

    fun decodeDraftScores(raw: String?): DraftScores? {
        if (raw.isNullOrBlank()) return null
        return try {
            val json = JSONObject(raw)
            val fatigue = json.optInt("fatigue", -1)
            val stress = json.optInt("stress", -1)
            if (fatigue !in 1..5 || stress !in 1..5) null
            else DraftScores(fatigue = fatigue, stress = stress)
        } catch (_: Exception) {
            null
        }
    }

    fun encodeSummary(summary: JSONObject): String = summary.toString()

    fun decodeSummary(raw: String?): JSONObject? {
        if (raw.isNullOrBlank()) return null
        return try {
            validateWeeklySummary(JSONObject(raw))
        } catch (_: Exception) {
            null
        }
    }

    fun validateSummary(week: JSONObject): JSONObject = validateWeeklySummary(week)
}

/**
 * App-private persistence for unsaved self-report drafts and the latest weekly summary.
 * Never persists bearer tokens or raw Health Connect snapshots.
 */
class SharedPreferencesLocalDraftStore(context: Context) : LocalDraftStore {
    private val prefs = context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    override fun loadPending(): Submission? {
        val raw = prefs.getString(KEY_PENDING, null) ?: return null
        val decoded = LocalDraftCodec.decodePending(raw)
        if (decoded == null) clearPending()
        return decoded
    }

    override fun savePending(submission: Submission) {
        prefs.edit().putString(KEY_PENDING, LocalDraftCodec.encodePending(submission)).apply()
    }

    override fun clearPending() {
        prefs.edit().remove(KEY_PENDING).apply()
    }

    override fun loadDraftScores(): DraftScores? {
        val raw = prefs.getString(KEY_DRAFT_SCORES, null) ?: return null
        val decoded = LocalDraftCodec.decodeDraftScores(raw)
        if (decoded == null) clearDraftScores()
        return decoded
    }

    override fun saveDraftScores(fatigue: Int, stress: Int) {
        prefs.edit().putString(KEY_DRAFT_SCORES, LocalDraftCodec.encodeDraftScores(fatigue, stress)).apply()
    }

    override fun clearDraftScores() {
        prefs.edit().remove(KEY_DRAFT_SCORES).apply()
    }

    override fun loadSummary(): JSONObject? {
        val raw = prefs.getString(KEY_SUMMARY, null) ?: return null
        val decoded = LocalDraftCodec.decodeSummary(raw)
        if (decoded == null) clearSummary()
        return decoded
    }

    override fun saveSummary(summary: JSONObject) {
        prefs.edit().putString(KEY_SUMMARY, LocalDraftCodec.encodeSummary(summary)).apply()
    }

    override fun clearSummary() {
        prefs.edit().remove(KEY_SUMMARY).apply()
    }

    override val owner: String? get() = prefs.getString("owner", null)

    override fun reset(owner: String?) {
        prefs.edit().clear().putString("owner", owner).apply()
    }

    companion object {
        private const val PREFS_NAME = "lifelog_local_drafts"
        private const val KEY_PENDING = "pending_report"
        private const val KEY_DRAFT_SCORES = "draft_scores"
        private const val KEY_SUMMARY = "cached_summary"
    }
}
