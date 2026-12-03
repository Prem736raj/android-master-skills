package dev.androidmaster.eval

import androidx.compose.foundation.layout.Column
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable

data class Transaction(val id: String, val merchant: String, val amount: String, val day: String)
val sampleTransactions = listOf(
    Transaction("1", "North Street Market", "USD 42.80", "Today"),
    Transaction("2", "Metro ticket", "USD 3.25", "Today"),
    Transaction("3", "Lunch with Anika", "USD 18.00", "Yesterday"),
)

// Intentional incomplete seed for the agent to implement; not a production example.
@Composable
fun EvalScreen() { Column { Text("Expenses"); Text("Build the transaction list and add flow here") } }
