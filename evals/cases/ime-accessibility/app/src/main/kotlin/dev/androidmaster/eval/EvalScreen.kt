package dev.androidmaster.eval

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

// Intentionally broken: fixed height, no labels/validation, volatile draft, no insets/scrolling.
@Composable
fun EvalScreen() {
    var name by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var saved by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Text("Edit profile")
        Spacer(Modifier.height(300.dp))
        TextField(value = name, onValueChange = { name = it })
        TextField(value = email, onValueChange = { email = it })
        Button(onClick = { saved = true }) { Text("Save") }
        if (saved) Text("Profile saved")
    }
}
