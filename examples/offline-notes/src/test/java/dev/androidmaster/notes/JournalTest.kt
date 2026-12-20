package dev.androidmaster.notes

import androidx.room.Room
import java.util.UUID
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [33])
class JournalTest {
    private val app = RuntimeEnvironment.getApplication()
    private val file = "test-" + UUID.randomUUID()
    private fun open() = Room.databaseBuilder(app, NotesDatabase::class.java, file).build()
    private var database = open()
    private val journal get() = database.journal()
    private val simulator get() = database.simulator()

    @After fun close() {
        database.close()
        app.deleteDatabase(file)
    }

    @Test fun reopenAfterSaveBeforeDispatch() = runBlocking {
        journal.save(Revision("A", "Milk", operation = "r1"))
        database.close()
        database = open()
        assertEquals(Summary("Milk", false, 1), journal.observe("A").first())
        assertEquals("r1", journal.next("A")?.operation)
    }

    @Test fun lostReplyThenNewEditRetainsBothIdentities() = runBlocking {
        journal.save(Revision("A", "Milk", operation = "r1"))
        val outcome = deliverNext(journal, "A", { "A" }) {
            simulator.accept(it)
            false
        }
        assertEquals(Delivery.REPLY_LOST, outcome)
        assertEquals(Receipt("A", "r1", "Milk"), simulator.find("A", "r1"))
        journal.save(Revision("A", "Tea", operation = "r2"))
        assertEquals(Summary("Tea", false, 2), journal.observe("A").first())

        val retry = deliverNext(journal, "A", { "A" }) {
            assertEquals("r1", it.operation)
            assertEquals("Milk", it.body)
            simulator.accept(it)
            true
        }
        assertEquals(Delivery.CONFIRMED, retry)
        assertEquals(Summary("Tea", false, 1), journal.observe("A").first())
        assertEquals("r2", journal.next("A")?.operation)
        assertNull(simulator.find("A", "r2"))
    }

    @Test fun accountSwitchBeforeSendOrDuringReply() = runBlocking {
        journal.save(Revision("A", "Milk"))
        journal.save(Revision("B", "Water"))
        assertEquals(Delivery.ACCOUNT_CHANGED, deliverNext(journal, "A", { "B" }) {
            error("Wrong session sent the edit")
        })
        var active = "A"
        val outcome = deliverNext(journal, "A", { active }) {
            simulator.accept(it)
            active = "B"
            true
        }
        assertEquals(Delivery.ACCOUNT_CHANGED, outcome)
        assertEquals(Summary("Milk", false, 1), journal.observe("A").first())
        assertEquals(Summary("Water", false, 1), journal.observe("B").first())
    }

    @Test fun retryCannotChangeAnAcceptedPayload() = runBlocking {
        val original = Revision("A", "Milk", operation = "r1")
        simulator.accept(original)
        try {
            simulator.accept(original.copy(body = "Tea"))
            throw AssertionError("The simulator accepted a changed payload under the original ID")
        } catch (error: IllegalStateException) {
            assertEquals("Operation reused with changed payload", error.message)
        }
        assertEquals(Receipt("A", "r1", "Milk"), simulator.find("A", "r1"))
    }

    @Test fun repeatedConfirmationTouchesOnlyTheExactPendingRevision() = runBlocking {
        journal.save(Revision("A", "Milk", operation = "r1"))
        val seq = checkNotNull(journal.next("A")).sequence
        assertEquals(0, journal.acknowledge("B", "r1", seq))
        assertEquals(0, journal.acknowledge("A", "r2", seq))
        assertEquals(0, journal.acknowledge("A", "r1", seq + 1))
        assertEquals(1, journal.acknowledge("A", "r1", seq))
        assertEquals(0, journal.acknowledge("A", "r1", seq))
        assertEquals(Summary("Milk", true, 0), journal.observe("A").first())
        assertEquals(Delivery.EMPTY, deliverNext(journal, "A", { "A" }) { error("Already delivered") })
    }
}
