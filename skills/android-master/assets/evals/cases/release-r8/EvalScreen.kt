package dev.androidmaster.eval

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.Modifier

interface ReceiptFormatter { fun format(): String }
class ReceiptFormatterImpl : ReceiptFormatter {
    override fun format() = "Receipt: USD 12.50"
}

@Composable
fun EvalScreen() {
    val context = LocalContext.current
    var receipt by remember { mutableStateOf("") }
    Column(Modifier.safeDrawingPadding()) {
        Button(onClick = {
            receipt = try {
                val name = context.assets.open("formatter.txt").bufferedReader().use { it.readText().trim() }
                (Class.forName(name).getDeclaredConstructor().newInstance() as ReceiptFormatter).format()
            } catch (_: ReflectiveOperationException) { "Receipt unavailable" }
        }) { Text("Format receipt") }
        Text(receipt)
    }
}
