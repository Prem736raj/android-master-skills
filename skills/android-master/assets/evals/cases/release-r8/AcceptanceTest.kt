package dev.androidmaster.eval

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import org.junit.Rule
import org.junit.Test

class AcceptanceTest {
    @get:Rule val compose = createAndroidComposeRule<MainActivity>()
    @Test fun formatsReceipt() {
        compose.onNodeWithText("Format receipt").performClick()
        compose.onNodeWithText("Receipt: USD 12.50").assertIsDisplayed()
    }
}
