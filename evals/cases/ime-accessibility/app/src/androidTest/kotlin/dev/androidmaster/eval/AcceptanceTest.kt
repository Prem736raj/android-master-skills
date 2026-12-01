package dev.androidmaster.eval

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import org.junit.Rule
import org.junit.Test

class AcceptanceTest {
    @get:Rule val compose = createAndroidComposeRule<MainActivity>()
    @Test fun labeledFieldsValidateAndKeepDraft() {
        compose.onNodeWithText("Save").assertIsNotEnabled()
        compose.onNodeWithText("Name").performTextInput("Anika")
        compose.onNodeWithText("Email").performTextInput("invalid")
        compose.onNodeWithText("Save").assertIsNotEnabled()
        compose.onNodeWithText("Email").performTextReplacement("anika@example.test")
        compose.activityRule.scenario.recreate()
        compose.onNodeWithText("Anika").assertExists()
        compose.onNodeWithText("Save").assertIsEnabled().performClick()
        compose.onNodeWithText("Profile saved").assertExists()
    }
}
