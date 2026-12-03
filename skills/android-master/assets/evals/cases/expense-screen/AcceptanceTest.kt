package dev.androidmaster.eval

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import org.junit.Rule
import org.junit.Test

class AcceptanceTest {
    @get:Rule val compose = createAndroidComposeRule<MainActivity>()
    @Test fun populatedListShowsRealContent() {
        sampleTransactions.forEach {
            compose.onNodeWithText(it.merchant).assertIsDisplayed()
            compose.onNodeWithText(it.amount).assertIsDisplayed()
        }
    }
    @Test fun addFlowValidatesAndSurvivesRecreation() {
        compose.onNodeWithText("Add expense").performClick()
        compose.onNodeWithText("Merchant").performTextInput("Corner bakery")
        compose.onNodeWithText("Amount").performTextInput("-1")
        compose.onNodeWithText("Save").assertIsNotEnabled()
        compose.onNodeWithText("Amount").performTextReplacement("7.50")
        compose.activityRule.scenario.recreate()
        compose.onNodeWithText("Corner bakery").assertExists()
        compose.onNodeWithText("Save").assertIsEnabled().performClick()
        compose.onNodeWithText("Corner bakery").assertIsDisplayed()
    }
}
