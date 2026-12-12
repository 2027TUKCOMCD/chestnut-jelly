package org.capstone.lifelog.data

import org.junit.Assert.*
import org.junit.Test

class TraceContextTest {
    @Test fun generatesValidUniqueW3CTraceparentHeaders() {
        val first = TraceContext.traceparent()
        val second = TraceContext.traceparent()
        assertTrue(TraceContext.isValidTraceparent(first))
        assertTrue(TraceContext.isValidTraceparent(second))
        assertNotEquals(first, second)
        assertTrue(first.endsWith("-01"))
    }

    @Test fun correlatesRequestsUnderSharedTraceIdWithDistinctSpanIds() {
        val traceId = TraceContext.newTraceId()
        val discovery = TraceContext.traceparent(traceId = traceId)
        val action = TraceContext.traceparent(traceId = traceId)
        assertTrue(TraceContext.isValidTraceparent(discovery))
        assertTrue(TraceContext.isValidTraceparent(action))
        assertEquals(discovery.split("-")[1], action.split("-")[1])
        assertNotEquals(discovery.split("-")[2], action.split("-")[2])
    }

    @Test fun rejectsMalformedOrZeroTraceparentValues() {
        assertFalse(TraceContext.isValidTraceparent(null))
        assertFalse(TraceContext.isValidTraceparent(""))
        assertFalse(TraceContext.isValidTraceparent("00-${"0".repeat(32)}-1111111111111111-01"))
        assertFalse(TraceContext.isValidTraceparent("00-11111111111111111111111111111111-${"0".repeat(16)}-01"))
        assertFalse(TraceContext.isValidTraceparent("01-11111111111111111111111111111111-1111111111111111-01"))
        assertFalse(TraceContext.isValidTraceparent("not-a-traceparent"))
    }
}
