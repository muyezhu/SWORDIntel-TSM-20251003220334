// Phase 5 Week 2: Android Telegram Integration
// WEB Agent + API-DESIGNER Coordination
// Transform Android app to manage actual Telegram accounts

package com.tsm.mobile.telegram

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.util.Log
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.launch
import com.tsm.mobile.network.TSMCompleteGrpcClient
import java.text.SimpleDateFormat
import java.util.*

/**
 * Android Telegram Integration for TSM Phase 5
 *
 * Features:
 * - Replace generic session UI with Telegram account management
 * - Remote control of desktop Telegram sessions
 * - Real-time sync with 500-session server
 * - Integration with existing TSM security (YubiKey + ZK proofs)
 */

class AndroidTelegramManager(
    private val context: Context,
    private val tsmClient: TSMCompleteGrpcClient,
    private val userId: String
) : ViewModel() {
    private val tag = "AndroidTelegram"

    private val _telegramAccounts = mutableStateOf<List<TelegramAccount>>(emptyList())
    val telegramAccounts: State<List<TelegramAccount>> = _telegramAccounts

    private val _telegramStatus = mutableStateOf(TelegramConnectionStatus.Unknown)
    val telegramStatus: State<TelegramConnectionStatus> = _telegramStatus

    private val _activeSwitching = mutableStateOf<String?>(null)
    val activeSwitching: State<String?> = _activeSwitching

    init {
        refreshTelegramAccounts()
        startStatusMonitoring()
    }

    /**
     * Load all Telegram accounts from TSM 500-session server
     */
    fun refreshTelegramAccounts() {
        viewModelScope.launch {
            try {
                Log.i(tag, "📋 Refreshing Telegram accounts...")

                _telegramStatus.value = TelegramConnectionStatus.Loading

                // Call TSM backend API for Telegram accounts
                val response = tsmClient.listTelegramAccounts(userId)

                when (response) {
                    is TelegramAccountsApiResult.Success -> {
                        _telegramAccounts.value = response.accounts
                        _telegramStatus.value = TelegramConnectionStatus.Connected

                        Log.i(tag, "✅ Loaded ${response.accounts.size} Telegram accounts")
                    }
                    is TelegramAccountsApiResult.Error -> {
                        _telegramStatus.value = TelegramConnectionStatus.Error(response.message)
                        Log.e(tag, "❌ Failed to load Telegram accounts: ${response.message}")
                    }
                }

            } catch (e: Exception) {
                Log.e(tag, "❌ Account refresh failed", e)
                _telegramStatus.value = TelegramConnectionStatus.Error("Refresh failed: ${e.message}")
            }
        }
    }

    /**
     * Switch to specific Telegram account (remote desktop control)
     */
    fun switchToTelegramAccount(account: TelegramAccount) {
        viewModelScope.launch {
            try {
                Log.i(tag, "🔄 Switching to Telegram account: ${account.username}")

                _activeSwitching.value = account.sessionId

                // Call TSM backend API to switch desktop Telegram
                val switchResponse = tsmClient.switchTelegramSession(account.sessionId)

                when (switchResponse) {
                    is TelegramSwitchApiResult.Success -> {
                        Log.i(tag, "✅ Telegram switch successful: ${account.username}")

                        // Update account status
                        updateAccountActiveStatus(account.sessionId)

                        // Show success notification
                        showTelegramSwitchNotification(
                            "Switched to ${account.username}",
                            "Desktop Telegram now using ${account.phoneNumber}"
                        )
                    }
                    is TelegramSwitchApiResult.Error -> {
                        Log.e(tag, "❌ Telegram switch failed: ${switchResponse.message}")

                        // Show error notification
                        showTelegramSwitchNotification(
                            "Switch Failed",
                            "Could not switch to ${account.username}: ${switchResponse.message}"
                        )
                    }
                }

                _activeSwitching.value = null

            } catch (e: Exception) {
                Log.e(tag, "❌ Switch operation failed", e)
                _activeSwitching.value = null
            }
        }
    }

    /**
     * Import new Telegram account into TSM
     */
    fun importTelegramAccount(accountName: String) {
        viewModelScope.launch {
            try {
                Log.i(tag, "📥 Importing Telegram account: $accountName")

                // Call TSM backend API to import current Telegram session
                val importResponse = tsmClient.importTelegramSession(userId, accountName)

                when (importResponse) {
                    is TelegramImportApiResult.Success -> {
                        Log.i(tag, "✅ Telegram import successful: $accountName")

                        // Refresh accounts to show new import
                        refreshTelegramAccounts()

                        // Show success notification
                        showTelegramSwitchNotification(
                            "Import Successful",
                            "Telegram account '$accountName' imported successfully"
                        )
                    }
                    is TelegramImportApiResult.Error -> {
                        Log.e(tag, "❌ Telegram import failed: ${importResponse.message}")

                        showTelegramSwitchNotification(
                            "Import Failed",
                            "Could not import account: ${importResponse.message}"
                        )
                    }
                }

            } catch (e: Exception) {
                Log.e(tag, "❌ Import operation failed", e)
            }
        }
    }

    /**
     * Start monitoring desktop Telegram status
     */
    private fun startStatusMonitoring() {
        viewModelScope.launch {
            while (true) {
                try {
                    // Get desktop Telegram status every 30 seconds
                    val statusResponse = tsmClient.getTelegramStatus(userId)

                    when (statusResponse) {
                        is TelegramStatusApiResult.Success -> {
                            // Update connection status based on desktop Telegram
                            _telegramStatus.value = if (statusResponse.isRunning) {
                                TelegramConnectionStatus.Connected
                            } else {
                                TelegramConnectionStatus.Disconnected
                            }
                        }
                        is TelegramStatusApiResult.Error -> {
                            _telegramStatus.value = TelegramConnectionStatus.Error(statusResponse.message)
                        }
                    }

                    kotlinx.coroutines.delay(30000) // 30 seconds

                } catch (e: Exception) {
                    Log.e(tag, "Status monitoring error", e)
                    kotlinx.coroutines.delay(30000)
                }
            }
        }
    }

    private fun updateAccountActiveStatus(activeSessionId: String) {
        val updatedAccounts = _telegramAccounts.value.map { account ->
            account.copy(isActive = account.sessionId == activeSessionId)
        }
        _telegramAccounts.value = updatedAccounts
    }

    private fun showTelegramSwitchNotification(title: String, message: String) {
        // TODO: Implement Android notification system
        Log.i(tag, "📱 Notification: $title - $message")
    }

    fun openTelegramApp() {
        try {
            // Open Telegram Android app if installed
            val telegramIntent = context.packageManager.getLaunchIntentForPackage("org.telegram.messenger")

            if (telegramIntent != null) {
                context.startActivity(telegramIntent)
                Log.i(tag, "📱 Opened Telegram Android app")
            } else {
                Log.w(tag, "⚠️ Telegram Android app not installed")
            }

        } catch (e: Exception) {
            Log.e(tag, "❌ Failed to open Telegram app", e)
        }
    }
}

/**
 * Telegram account data structure
 */
data class TelegramAccount(
    val sessionId: String,
    val phoneNumber: String,
    val username: String,
    val displayName: String,
    val profilePhoto: String?,
    val lastAccessed: String,
    val isActive: Boolean,
    val accountType: String, // personal, business, bot
    val securityLevel: String
)

/**
 * Connection status for desktop Telegram
 */
sealed class TelegramConnectionStatus {
    object Unknown : TelegramConnectionStatus()
    object Loading : TelegramConnectionStatus()
    object Connected : TelegramConnectionStatus()
    object Disconnected : TelegramConnectionStatus()
    data class Error(val message: String) : TelegramConnectionStatus()
}

/**
 * API result classes for Telegram operations
 */
sealed class TelegramAccountsApiResult {
    data class Success(val accounts: List<TelegramAccount>) : TelegramAccountsApiResult()
    data class Error(val message: String) : TelegramAccountsApiResult()
}

sealed class TelegramSwitchApiResult {
    object Success : TelegramSwitchApiResult()
    data class Error(val message: String) : TelegramSwitchApiResult()
}

sealed class TelegramImportApiResult {
    data class Success(val sessionId: String) : TelegramImportApiResult()
    data class Error(val message: String) : TelegramImportApiResult()
}

sealed class TelegramStatusApiResult {
    data class Success(val isRunning: Boolean, val currentAccount: String?) : TelegramStatusApiResult()
    data class Error(val message: String) : TelegramStatusApiResult()
}

/**
 * Main Telegram Account Management Screen
 */
@Composable
fun TelegramAccountManagementScreen(
    telegramManager: AndroidTelegramManager,
    onAccountSwitch: (TelegramAccount) -> Unit = {}
) {
    val accounts by telegramManager.telegramAccounts
    val status by telegramManager.telegramStatus
    val activeSwitching by telegramManager.activeSwitching

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Telegram connection status header
        TelegramConnectionStatusCard(status)

        // Telegram account controls
        TelegramAccountControls(
            onRefresh = { telegramManager.refreshTelegramAccounts() },
            onImport = { accountName -> telegramManager.importTelegramAccount(accountName) },
            onOpenTelegram = { telegramManager.openTelegramApp() },
            isLoading = status == TelegramConnectionStatus.Loading
        )

        // Telegram account list
        when (status) {
            is TelegramConnectionStatus.Loading -> {
                TelegramLoadingIndicator()
            }
            is TelegramConnectionStatus.Connected -> {
                if (accounts.isNotEmpty()) {
                    TelegramAccountList(
                        accounts = accounts,
                        activeSwitching = activeSwitching,
                        onAccountSwitch = { account ->
                            telegramManager.switchToTelegramAccount(account)
                            onAccountSwitch(account)
                        }
                    )
                } else {
                    TelegramEmptyState(
                        onImport = { telegramManager.importTelegramAccount("My Telegram") }
                    )
                }
            }
            is TelegramConnectionStatus.Error -> {
                TelegramErrorState(
                    errorMessage = status.message,
                    onRetry = { telegramManager.refreshTelegramAccounts() }
                )
            }
            else -> {
                TelegramDisconnectedState(
                    onConnect = { telegramManager.refreshTelegramAccounts() }
                )
            }
        }
    }
}

@Composable
fun TelegramConnectionStatusCard(status: TelegramConnectionStatus) {
    Card(
        colors = CardDefaults.cardColors(
            containerColor = when (status) {
                is TelegramConnectionStatus.Connected -> MaterialTheme.colorScheme.primaryContainer
                is TelegramConnectionStatus.Error -> MaterialTheme.colorScheme.errorContainer
                else -> MaterialTheme.colorScheme.surfaceVariant
            }
        )
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column {
                Text(
                    text = "Telegram Session Manager",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = when (status) {
                        is TelegramConnectionStatus.Connected -> "Connected to desktop Telegram"
                        is TelegramConnectionStatus.Loading -> "Connecting to Telegram server..."
                        is TelegramConnectionStatus.Disconnected -> "Desktop Telegram not running"
                        is TelegramConnectionStatus.Error -> "Connection error: ${status.message}"
                        else -> "Telegram status unknown"
                    },
                    style = MaterialTheme.typography.bodyMedium
                )
            }

            Icon(
                imageVector = when (status) {
                    is TelegramConnectionStatus.Connected -> Icons.Default.CheckCircle
                    is TelegramConnectionStatus.Loading -> Icons.Default.Sync
                    is TelegramConnectionStatus.Error -> Icons.Default.Error
                    else -> Icons.Default.Help
                },
                contentDescription = "Connection Status",
                tint = when (status) {
                    is TelegramConnectionStatus.Connected -> MaterialTheme.colorScheme.primary
                    is TelegramConnectionStatus.Error -> MaterialTheme.colorScheme.error
                    else -> MaterialTheme.colorScheme.onSurfaceVariant
                },
                modifier = Modifier.size(24.dp)
            )
        }
    }
}

@Composable
fun TelegramAccountControls(
    onRefresh: () -> Unit,
    onImport: (String) -> Unit,
    onOpenTelegram: () -> Unit,
    isLoading: Boolean
) {
    var showImportDialog by remember { mutableStateOf(false) }

    Card {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Button(
                onClick = onRefresh,
                enabled = !isLoading,
                modifier = Modifier.weight(1f)
            ) {
                Icon(Icons.Default.Refresh, contentDescription = null)
                Spacer(modifier = Modifier.width(4.dp))
                Text("Refresh")
            }

            Button(
                onClick = { showImportDialog = true },
                enabled = !isLoading,
                modifier = Modifier.weight(1f)
            ) {
                Icon(Icons.Default.Add, contentDescription = null)
                Spacer(modifier = Modifier.width(4.dp))
                Text("Import")
            }

            Button(
                onClick = onOpenTelegram,
                modifier = Modifier.weight(1f)
            ) {
                Icon(Icons.Default.Launch, contentDescription = null)
                Spacer(modifier = Modifier.width(4.dp))
                Text("Open")
            }
        }
    }

    // Import dialog
    if (showImportDialog) {
        TelegramImportDialog(
            onImport = { accountName ->
                onImport(accountName)
                showImportDialog = false
            },
            onDismiss = { showImportDialog = false }
        )
    }
}

@Composable
fun TelegramAccountList(
    accounts: List<TelegramAccount>,
    activeSwitching: String?,
    onAccountSwitch: (TelegramAccount) -> Unit
) {
    LazyColumn(
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        item {
            Text(
                text = "Telegram Accounts (${accounts.size}/100)",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Medium
            )
        }

        items(accounts) { account ->
            TelegramAccountCard(
                account = account,
                isSwitching = activeSwitching == account.sessionId,
                onSwitch = { onAccountSwitch(account) }
            )
        }
    }
}

@Composable
fun TelegramAccountCard(
    account: TelegramAccount,
    isSwitching: Boolean,
    onSwitch: () -> Unit
) {
    Card(
        onClick = if (!isSwitching) onSwitch else { {} },
        modifier = Modifier.fillMaxWidth(),
        elevation = CardDefaults.cardElevation(defaultElevation = if (account.isActive) 8.dp else 2.dp),
        colors = CardDefaults.cardColors(
            containerColor = if (account.isActive)
                MaterialTheme.colorScheme.primaryContainer
            else
                MaterialTheme.colorScheme.surface
        )
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            // Profile photo or initials
            TelegramProfileImage(
                profilePhoto = account.profilePhoto,
                displayName = account.displayName,
                isActive = account.isActive
            )

            // Account information
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = account.displayName.ifEmpty { account.username },
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Medium
                )

                Text(
                    text = "@${account.username}",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.primary
                )

                Text(
                    text = account.phoneNumber,
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )

                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(
                        imageVector = when (account.accountType) {
                            "business" -> Icons.Default.Business
                            "bot" -> Icons.Default.SmartToy
                            else -> Icons.Default.Person
                        },
                        contentDescription = account.accountType,
                        modifier = Modifier.size(16.dp),
                        tint = MaterialTheme.colorScheme.onSurfaceVariant
                    )

                    Text(
                        text = account.accountType.replaceFirstChar { it.uppercase() },
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            }

            // Status and controls
            Column(horizontalAlignment = Alignment.End) {
                if (isSwitching) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(24.dp),
                        strokeWidth = 2.dp
                    )
                    Text(
                        text = "Switching...",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.primary
                    )
                } else if (account.isActive) {
                    Icon(
                        imageVector = Icons.Default.CheckCircle,
                        contentDescription = "Active",
                        tint = MaterialTheme.colorScheme.primary,
                        modifier = Modifier.size(24.dp)
                    )
                    Text(
                        text = "Active",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.Medium
                    )
                } else {
                    IconButton(onClick = onSwitch) {
                        Icon(
                            imageVector = Icons.Default.PlayArrow,
                            contentDescription = "Switch to this account",
                            tint = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }

                // Last accessed time
                Text(
                    text = formatLastAccessed(account.lastAccessed),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        }
    }
}

@Composable
fun TelegramProfileImage(
    profilePhoto: String?,
    displayName: String,
    isActive: Boolean
) {
    Box(
        modifier = Modifier
            .size(48.dp)
            .clip(CircleShape),
        contentAlignment = Alignment.Center
    ) {
        if (profilePhoto != null) {
            // TODO: Load actual profile photo
            // For Phase 5 implementation, show initials
            Card(
                colors = CardDefaults.cardColors(
                    containerColor = if (isActive)
                        MaterialTheme.colorScheme.primary
                    else
                        MaterialTheme.colorScheme.primaryContainer
                ),
                modifier = Modifier.fillMaxSize()
            ) {
                Box(
                    modifier = Modifier.fillMaxSize(),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = getInitials(displayName),
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = if (isActive)
                            MaterialTheme.colorScheme.onPrimary
                        else
                            MaterialTheme.colorScheme.onPrimaryContainer
                    )
                }
            }
        } else {
            // Show initials for accounts without profile photos
            Card(
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.secondaryContainer
                ),
                modifier = Modifier.fillMaxSize()
            ) {
                Box(
                    modifier = Modifier.fillMaxSize(),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = getInitials(displayName),
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onSecondaryContainer
                    )
                }
            }
        }

        // Active indicator
        if (isActive) {
            Box(
                modifier = Modifier
                    .size(16.dp)
                    .clip(CircleShape)
                    .align(Alignment.BottomEnd)
            ) {
                Icon(
                    imageVector = Icons.Default.CheckCircle,
                    contentDescription = "Active",
                    tint = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.fillMaxSize()
                )
            }
        }
    }
}

@Composable
fun TelegramImportDialog(
    onImport: (String) -> Unit,
    onDismiss: () -> Unit
) {
    var accountName by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = {
            Text("Import Telegram Account")
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                Text(
                    text = "Import your current Telegram Desktop session into TSM for secure management.",
                    style = MaterialTheme.typography.bodyMedium
                )

                OutlinedTextField(
                    value = accountName,
                    onValueChange = { accountName = it },
                    label = { Text("Account Name") },
                    placeholder = { Text("My Telegram Account") },
                    modifier = Modifier.fillMaxWidth()
                )

                Text(
                    text = "Note: This will import your currently active Telegram Desktop session.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        },
        confirmButton = {
            Button(
                onClick = { onImport(accountName) },
                enabled = accountName.isNotBlank()
            ) {
                Text("Import")
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text("Cancel")
            }
        }
    )
}

@Composable
fun TelegramEmptyState(
    onImport: () -> Unit
) {
    Column(
        modifier = Modifier.fillMaxWidth(),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Icon(
            imageVector = Icons.Default.Telegram,
            contentDescription = null,
            modifier = Modifier.size(64.dp),
            tint = MaterialTheme.colorScheme.onSurfaceVariant
        )

        Text(
            text = "No Telegram Accounts",
            style = MaterialTheme.typography.titleLarge,
            fontWeight = FontWeight.Medium
        )

        Text(
            text = "Import your Telegram Desktop sessions to manage them securely with TSM.",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )

        Button(
            onClick = onImport,
            modifier = Modifier.fillMaxWidth(0.6f)
        ) {
            Icon(Icons.Default.Add, contentDescription = null)
            Spacer(modifier = Modifier.width(8.dp))
            Text("Import First Account")
        }
    }
}

@Composable
fun TelegramLoadingIndicator() {
    Box(
        modifier = Modifier.fillMaxWidth(),
        contentAlignment = Alignment.Center
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            CircularProgressIndicator()
            Text(
                text = "Loading Telegram accounts...",
                style = MaterialTheme.typography.bodyMedium
            )
        }
    }
}

@Composable
fun TelegramErrorState(
    errorMessage: String,
    onRetry: () -> Unit
) {
    Card(
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.errorContainer
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Icon(
                imageVector = Icons.Default.Error,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.onErrorContainer
            )

            Text(
                text = "Connection Error",
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.onErrorContainer
            )

            Text(
                text = errorMessage,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onErrorContainer
            )

            Button(
                onClick = onRetry,
                colors = ButtonDefaults.buttonColors(
                    containerColor = MaterialTheme.colorScheme.error
                )
            ) {
                Text("Retry Connection")
            }
        }
    }
}

@Composable
fun TelegramDisconnectedState(
    onConnect: () -> Unit
) {
    Card {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Icon(
                imageVector = Icons.Default.CloudOff,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.onSurfaceVariant
            )

            Text(
                text = "Desktop Telegram Disconnected",
                style = MaterialTheme.typography.titleMedium
            )

            Text(
                text = "Start Telegram Desktop to manage sessions remotely.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )

            Button(onClick = onConnect) {
                Text("Connect to Desktop")
            }
        }
    }
}

// Helper functions
private fun getInitials(displayName: String): String {
    return displayName.split(" ")
        .take(2)
        .mapNotNull { it.firstOrNull()?.uppercase() }
        .joinToString("")
        .ifEmpty { "T" }
}

private fun formatLastAccessed(lastAccessed: String): String {
    return try {
        // TODO: Implement proper date formatting
        "Recently"
    } catch (e: Exception) {
        "Unknown"
    }
}

// Extension functions for TSM gRPC client
suspend fun TSMCompleteGrpcClient.listTelegramAccounts(userId: String): TelegramAccountsApiResult {
    return try {
        // TODO: Implement actual gRPC call to list Telegram accounts
        // Use existing TSM APIs extended with Telegram functionality

        // Simulation for Phase 5 implementation
        val sampleAccounts = listOf(
            TelegramAccount(
                sessionId = "telegram_session_1",
                phoneNumber = "+1234567890",
                username = "alice_telegram",
                displayName = "Alice Smith",
                profilePhoto = null,
                lastAccessed = "2025-09-17T10:30:00",
                isActive = true,
                accountType = "personal",
                securityLevel = "QUANTUMGUARD_PROTECTED"
            )
        )

        TelegramAccountsApiResult.Success(sampleAccounts)

    } catch (e: Exception) {
        TelegramAccountsApiResult.Error("Failed to list accounts: ${e.message}")
    }
}

suspend fun TSMCompleteGrpcClient.switchTelegramSession(sessionId: String): TelegramSwitchApiResult {
    return try {
        // TODO: Implement actual gRPC call to switch Telegram session
        // Use TSM SwitchSession API extended for Telegram

        // Simulation for Phase 5 implementation
        kotlinx.coroutines.delay(3000) // Simulate 3-second switch time

        TelegramSwitchApiResult.Success

    } catch (e: Exception) {
        TelegramSwitchApiResult.Error("Switch failed: ${e.message}")
    }
}

suspend fun TSMCompleteGrpcClient.importTelegramSession(userId: String, sessionName: String): TelegramImportApiResult {
    return try {
        // TODO: Implement actual gRPC call to import Telegram session
        // Use TSM session creation API extended for Telegram

        // Simulation for Phase 5 implementation
        kotlinx.coroutines.delay(2000) // Simulate import time

        TelegramImportApiResult.Success("telegram_session_${System.currentTimeMillis()}")

    } catch (e: Exception) {
        TelegramImportApiResult.Error("Import failed: ${e.message}")
    }
}

suspend fun TSMCompleteGrpcClient.getTelegramStatus(userId: String): TelegramStatusApiResult {
    return try {
        // TODO: Implement actual gRPC call to get Telegram status
        // Use new Telegram status API

        // Simulation for Phase 5 implementation
        TelegramStatusApiResult.Success(
            isRunning = true,
            currentAccount = "alice_telegram"
        )

    } catch (e: Exception) {
        TelegramStatusApiResult.Error("Status check failed: ${e.message}")
    }
}