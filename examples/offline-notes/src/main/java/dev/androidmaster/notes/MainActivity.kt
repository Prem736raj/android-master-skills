package dev.androidmaster.notes

import android.app.Application
import android.database.sqlite.SQLiteException
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.*
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import androidx.room.Room
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.launch

class NotesApp : Application() {
    val db by lazy { Room.databaseBuilder(this, NotesDatabase::class.java, "notes.db").build() }
}

class MainActivity : ComponentActivity() {
    private val screen by viewModels<NotesModel> {
        viewModelFactory { initializer { NotesModel((application as NotesApp).db) } }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MaterialTheme(colorScheme = if (isSystemInDarkTheme()) darkColorScheme() else lightColorScheme()) {
                Surface(Modifier.fillMaxSize()) {
                    val latest by screen.latest.collectAsStateWithLifecycle(initialValue = null)
                    Notes(
                        latest, screen.draft, screen.busy, screen.message,
                        onDraft = screen::edit, onSave = screen::save, onSend = screen::send,
                    )
                }
            }
        }
    }
}

class NotesModel(private val db: NotesDatabase) : ViewModel() {
    private val account = "demo"
    val latest = db.journal().observe(account).catch { failure ->
        if (failure !is SQLiteException) throw failure
        message = R.string.failure
    }
    var draft by mutableStateOf("")
        private set
    var busy by mutableStateOf(false)
        private set
    var message by mutableStateOf<Int?>(null)
        private set

    fun edit(body: String) {
        if (busy) return
        draft = body
        message = null
    }

    fun save() = perform {
        if (draft.isNotBlank()) {
            db.journal().save(Revision(account, draft))
            draft = ""
        }
    }

    fun send(loseReply: Boolean) = perform {
        val outcome = deliverNext(db.journal(), account, { account }) {
            db.simulator().accept(it)
            !loseReply
        }
        message = when (outcome) {
            Delivery.REPLY_LOST -> R.string.lost
            Delivery.CONFIRMED -> R.string.confirmed
            else -> null
        }
    }

    private fun perform(action: suspend () -> Unit) {
        if (busy) return
        busy = true
        message = null
        viewModelScope.launch {
            try {
                action()
            } catch (_: SQLiteException) {
                message = R.string.failure
            } finally {
                busy = false
            }
        }
    }
}

@Composable
fun Notes(
    latest: Summary?,
    draft: String,
    busy: Boolean,
    message: Int?,
    onDraft: (String) -> Unit,
    onSave: () -> Unit,
    onSend: (Boolean) -> Unit,
    modifier: Modifier = Modifier,
) {
    val type = MaterialTheme.typography
    val colors = MaterialTheme.colorScheme
    val focus = LocalFocusManager.current
    Column(
        modifier.safeDrawingPadding().imePadding().verticalScroll(rememberScrollState())
            .wrapContentWidth(Alignment.CenterHorizontally).widthIn(max = 560.dp)
            .fillMaxWidth().padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text(stringResource(R.string.app_name), Modifier.semantics { heading() }, style = type.headlineLarge)
        Text(stringResource(R.string.hint), color = colors.onSurfaceVariant)
        OutlinedTextField(
            value = draft,
            onValueChange = onDraft,
            label = { Text(stringResource(R.string.draft)) },
            modifier = Modifier.fillMaxWidth(),
            readOnly = busy,
            minLines = 2,
            maxLines = 5,
        )
        Button(onClick = {
            focus.clearFocus()
            onSave()
        }, enabled = !busy && draft.isNotBlank()) {
            Text(stringResource(R.string.save))
        }
        HorizontalDivider()
        if (latest == null) {
            Text(stringResource(R.string.empty))
        } else {
            Text(stringResource(R.string.saved), Modifier.semantics { heading() }, style = type.titleMedium)
            Text(latest.body, style = type.bodyLarge)
            Text(stringResource(if (latest.confirmed) R.string.delivered else R.string.pending),
                color = colors.primary)
            if (latest.waiting > 0) {
                Text(stringResource(R.string.queue, latest.waiting), style = type.labelLarge)
                OutlinedButton(onClick = { onSend(false) }, enabled = !busy) {
                    Text(stringResource(R.string.retry))
                }
                TextButton(onClick = { onSend(true) }, enabled = !busy) {
                    Text(stringResource(R.string.drop))
                }
            }
        }
        if (message != null) {
            Text(stringResource(message), Modifier.semantics { liveRegion = LiveRegionMode.Polite })
        }
    }
}
