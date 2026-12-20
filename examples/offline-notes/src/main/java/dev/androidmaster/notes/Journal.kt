package dev.androidmaster.notes

import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Index
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase
import androidx.room.Transaction
import java.util.UUID
import kotlinx.coroutines.flow.Flow

// Each saved revision is its own durable pending operation. Editing appends a
// new row so a retry never changes the payload of an earlier request.
@Entity(indices = [Index("operation", unique = true), Index("account", "sequence")])
data class Revision(
    val account: String,
    val body: String,
    val operation: String = UUID.randomUUID().toString(),
    @PrimaryKey(autoGenerate = true) val sequence: Long = 0,
    val confirmed: Boolean = false,
)

data class Summary(val body: String, val confirmed: Boolean, val waiting: Int)

@Dao
interface Journal {
    @Insert
    suspend fun save(revision: Revision)

    @Query("""
        SELECT body, confirmed,
            (SELECT COUNT(*) FROM Revision WHERE account = :account AND confirmed = 0) AS waiting
        FROM Revision WHERE account = :account ORDER BY sequence DESC LIMIT 1
    """)
    fun observe(account: String): Flow<Summary?>

    @Query("SELECT * FROM Revision WHERE account = :account AND confirmed = 0 ORDER BY sequence LIMIT 1")
    suspend fun next(account: String): Revision?

    @Query("""
        UPDATE Revision SET confirmed = 1 WHERE account = :account AND operation = :operation
        AND sequence = :sequence AND confirmed = 0
    """)
    suspend fun acknowledge(account: String, operation: String, sequence: Long): Int
}

// A second table stands in for an idempotent server. Its commit and the
// local acknowledgement deliberately do not share a transaction.
@Entity(primaryKeys = ["account", "operation"])
data class Receipt(val account: String, val operation: String, val body: String)

@Dao
interface Simulator {
    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertOnce(receipt: Receipt)

    @Query("SELECT * FROM Receipt WHERE account = :account AND operation = :operation")
    suspend fun find(account: String, operation: String): Receipt?

    @Transaction
    suspend fun accept(edit: Revision) {
        val receipt = Receipt(edit.account, edit.operation, edit.body)
        insertOnce(receipt)
        check(find(edit.account, edit.operation) == receipt) { "Operation reused with changed payload" }
    }
}

@Database(entities = [Revision::class, Receipt::class], version = 1)
abstract class NotesDatabase : RoomDatabase() {
    abstract fun journal(): Journal
    abstract fun simulator(): Simulator
}

enum class Delivery { EMPTY, ACCOUNT_CHANGED, REPLY_LOST, ALREADY_CONFIRMED, CONFIRMED }

// Deliberately user-initiated. A restart discovers pending rows without
// relying on a callback, an in-memory queue or a background scheduler.
suspend fun deliverNext(
    journal: Journal,
    account: String,
    activeAccount: () -> String?,
    send: suspend (Revision) -> Boolean,
): Delivery {
    val edit = journal.next(account) ?: return Delivery.EMPTY
    if (activeAccount() != account) return Delivery.ACCOUNT_CHANGED
    val received = send(edit)
    if (activeAccount() != account) return Delivery.ACCOUNT_CHANGED
    if (!received) return Delivery.REPLY_LOST
    val changed = journal.acknowledge(account, edit.operation, edit.sequence)
    return if (changed == 1) Delivery.CONFIRMED else Delivery.ALREADY_CONFIRMED
}
