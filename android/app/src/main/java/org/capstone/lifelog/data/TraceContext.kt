package org.capstone.lifelog.data

import java.security.SecureRandom

object TraceContext {
    private val random = SecureRandom()
    private val traceparentPattern = Regex("^00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}$")
    private const val ZERO_TRACE_ID = "00000000000000000000000000000000"
    private const val ZERO_SPAN_ID = "0000000000000000"

    fun newTraceId(): String = randomHex(16)

    fun newSpanId(): String = randomHex(8)

    fun traceparent(
        traceId: String = newTraceId(),
        spanId: String = newSpanId(),
        sampled: Boolean = true
    ): String {
        val flags = if (sampled) "01" else "00"
        return "00-$traceId-$spanId-$flags"
    }

    fun isValidTraceparent(value: String?): Boolean {
        if (value == null || !traceparentPattern.matches(value)) return false
        val parts = value.split("-")
        return parts[1] != ZERO_TRACE_ID && parts[2] != ZERO_SPAN_ID
    }

    private fun randomHex(byteCount: Int): String {
        val bytes = ByteArray(byteCount)
        while (true) {
            random.nextBytes(bytes)
            if (bytes.any { it.toInt() != 0 }) {
                return bytes.joinToString("") { "%02x".format(it) }
            }
        }
    }
}
