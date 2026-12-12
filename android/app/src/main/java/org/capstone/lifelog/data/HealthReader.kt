package org.capstone.lifelog.data

import android.content.Context
import android.content.pm.PackageManager
import android.health.connect.*
import android.health.connect.datatypes.Device
import android.health.connect.datatypes.HeartRateRecord
import android.health.connect.datatypes.Record
import android.health.connect.datatypes.SleepSessionRecord
import android.health.connect.datatypes.StepsRecord
import android.os.Build
import android.os.OutcomeReceiver
import androidx.annotation.RequiresApi
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.capstone.lifelog.domain.DeviceSnapshot
import org.capstone.lifelog.domain.HealthDataSource
import org.capstone.lifelog.domain.SNAPSHOT_RECORD_LIMIT
import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant
import java.time.ZoneId
import java.util.concurrent.Executor
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
import kotlin.coroutines.suspendCoroutine

internal fun JSONArray.addSnapshotRecord(record: JSONObject) {
    require(length() < SNAPSHOT_RECORD_LIMIT) {
        "조회 결과가 서버 한도 ${"%,d".format(SNAPSHOT_RECORD_LIMIT)}건을 초과합니다."
    }
    put(record)
}

val readPermissions = mapOf(
    "steps" to "android.permission.health.READ_STEPS",
    "heart" to "android.permission.health.READ_HEART_RATE",
    "sleep" to "android.permission.health.READ_SLEEP"
)

fun readableKinds(granted: (String) -> Boolean) = readPermissions.filterValues(granted).keys

fun Context.readableHealthKinds() = readableKinds { checkSelfPermission(it) == PackageManager.PERMISSION_GRANTED }

class HealthConnectDataSource(context: Context) : HealthDataSource {
    private val appContext = context.applicationContext

    override fun readableKinds(): Set<String> = appContext.readableHealthKinds()

    override suspend fun readSnapshot(): DeviceSnapshot {
        require(Build.VERSION.SDK_INT >= 34) { "기기 기록 조회에는 Android 14 이상이 필요합니다." }
        val reader = HealthReader(appContext)
        val payload = withContext(Dispatchers.IO) { reader.snapshot() }
        return DeviceSnapshot(payload = payload, allowedKinds = reader.allowed)
    }
}

@RequiresApi(34)
class HealthReader(context: Context) {
    val allowed = context.readableHealthKinds()
    private val manager = requireNotNull(context.getSystemService(HealthConnectManager::class.java)) {
        "이 기기에서 Health Connect를 사용할 수 없습니다. 시스템 설정을 확인하세요."
    }
    private val direct = Executor { it.run() }

    private suspend fun <T> query(run: (OutcomeReceiver<T, HealthConnectException>) -> Unit): T =
        suspendCoroutine { continuation ->
            run(object : OutcomeReceiver<T, HealthConnectException> {
                override fun onResult(result: T) = continuation.resume(result)
                override fun onError(error: HealthConnectException) = continuation.resumeWithException(error)
            })
        }

    private suspend fun <T : Record> read(type: Class<T>, range: TimeInstantRangeFilter, visit: (T) -> Unit) {
        var page = -1L
        do {
            val builder = ReadRecordsRequestUsingFilters.Builder(type).setTimeRangeFilter(range)
            if (page != -1L) builder.setPageToken(page)
            val response = query<ReadRecordsResponse<T>> { manager.readRecords(builder.build(), direct, it) }
            response.records.forEach(visit)
            page = response.nextPageToken
        } while (page != -1L)
    }

    suspend fun snapshot(): JSONObject {
        require(allowed.isNotEmpty()) { "설정에서 건강 기록 읽기 권한을 하나 이상 허용하세요." }
        val zone = ZoneId.systemDefault()
        val end = Instant.ofEpochMilli(System.currentTimeMillis())
        val first = end.atZone(zone).toLocalDate().minusDays(6)
        val start = first.atStartOfDay(zone).toInstant()
        val rows = JSONArray()
        fun range(a: Instant, b: Instant) = TimeInstantRangeFilter.Builder().setStartTime(a).setEndTime(b).build()
        fun device(record: Record) = when (record.metadata.device.type) {
            Device.DEVICE_TYPE_WATCH -> "watch"
            Device.DEVICE_TYPE_PHONE -> "phone"
            else -> "unknown"
        }
        fun add(id: String, kind: String, a: Instant, b: Instant, value: Long, source: String,
                device: String = "unknown", sessionEnd: Instant? = null) {
            if (a >= end || b < start) return
            rows.addSnapshotRecord(JSONObject().put("id", id).put("kind", kind).put("start", a.toString()).put("end", b.toString())
                .put("value", value).put("source", source)
                .put("device", device).put("session_end", sessionEnd?.toString()))
        }
        if ("steps" in allowed) for (offset in 0L..6L) {
            val day = first.plusDays(offset)
            val a = day.atStartOfDay(zone).toInstant()
            val b = minOf(day.plusDays(1).atStartOfDay(zone).toInstant(), end)
            if (a >= b) continue
            val metric = StepsRecord.STEPS_COUNT_TOTAL
            val request = AggregateRecordsRequest.Builder<Long>(range(a, b)).addAggregationType(metric).build()
            val result = query<AggregateRecordsResponse<Long>> { manager.aggregate(request, direct, it) }
            result.get(metric)?.let { add("steps-$day", "steps", a, b, it, "Health Connect") }
        }
        if ("heart" in allowed) read(HeartRateRecord::class.java, range(start, end)) { record ->
            record.samples.forEachIndexed { index, sample ->
                add("${record.metadata.id}-$index", "heart", sample.time, sample.time,
                    sample.beatsPerMinute, record.metadata.dataOrigin.packageName, device(record))
            }
        }
        if ("sleep" in allowed) read(SleepSessionRecord::class.java, range(start, end)) { record ->
            record.stages.forEachIndexed { index, stage ->
                val value = when (stage.type) {
                    2 -> 1L // asleep, stage unspecified
                    4 -> 3L // light
                    5 -> 4L // deep
                    6 -> 5L // REM
                    else -> return@forEachIndexed
                }
                add("${record.metadata.id}-$index", "sleep", stage.startTime, stage.endTime,
                    value, record.metadata.dataOrigin.packageName, device(record), record.endTime)
            }
        }
        return JSONObject().put("timezone", zone.id).put("start", start.toString()).put("end", end.toString()).put("records", rows)
    }
}
