# Android UI Specifications for Telegram Integration

## Overview

This document provides comprehensive Android UI specifications for TSM Phase 5 Telegram integration, designed specifically for Android platforms using Jetpack Compose. The specifications cover material design principles, responsive layouts, gesture-based interactions, and performance optimizations tailored for managing 500+ Telegram accounts on mobile devices.

## 1. Android Architecture and Technology Stack

### 1.1 Core Technologies

#### Technology Stack
```kotlin
// Build configuration (app/build.gradle.kts)
android {
    compileSdk = 34

    defaultConfig {
        applicationId = "com.tsm.mobile"
        minSdk = 26  // Android 8.0+
        targetSdk = 34
        versionCode = 1
        versionName = "1.0.0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
    }

    composeOptions {
        kotlinCompilerExtensionVersion = "1.5.4"
    }
}

dependencies {
    // Jetpack Compose BOM
    implementation(platform("androidx.compose:compose-bom:2023.10.01"))

    // Core Compose libraries
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")

    // Navigation
    implementation("androidx.navigation:navigation-compose:2.7.4")

    // ViewModel and lifecycle
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.7.0")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.7.0")

    // State management
    implementation("androidx.compose.runtime:runtime-livedata")

    // Image loading
    implementation("io.coil-kt:coil-compose:2.5.0")

    // Networking
    implementation("io.grpc:grpc-okhttp:1.58.0")
    implementation("io.grpc:grpc-protobuf-lite:1.58.0")
    implementation("io.grpc:grpc-stub:1.58.0")

    // Security
    implementation("androidx.security:security-crypto:1.1.0-alpha06")
    implementation("androidx.biometric:biometric:1.1.0")

    // Local database
    implementation("androidx.room:room-runtime:2.6.0")
    implementation("androidx.room:room-ktx:2.6.0")
    kapt("androidx.room:room-compiler:2.6.0")

    // Preferences
    implementation("androidx.datastore:datastore-preferences:1.0.0")

    // Animation
    implementation("androidx.compose.animation:animation:1.5.4")
    implementation("androidx.compose.animation:animation-graphics:1.5.4")

    // Testing
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.compose.ui:ui-test-junit4")
    debugImplementation("androidx.compose.ui:ui-tooling")
}
```

### 1.2 Application Architecture

#### MVVM with Clean Architecture
```kotlin
// Application structure
src/
├── main/
│   ├── java/com/tsm/mobile/
│   │   ├── data/              // Data layer
│   │   │   ├── local/         // Room database, DataStore
│   │   │   ├── remote/        // gRPC services, API clients
│   │   │   ├── repository/    // Repository implementations
│   │   │   └── model/         // Data models
│   │   ├── domain/            // Business logic layer
│   │   │   ├── model/         // Domain models
│   │   │   ├── repository/    // Repository interfaces
│   │   │   └── usecase/       // Use cases
│   │   ├── presentation/      // UI layer
│   │   │   ├── screen/        // Compose screens
│   │   │   ├── component/     // Reusable UI components
│   │   │   ├── theme/         // Material 3 theming
│   │   │   ├── navigation/    // Navigation handling
│   │   │   └── viewmodel/     // ViewModels
│   │   ├── di/                // Dependency injection (Hilt)
│   │   └── util/              // Utilities and extensions
│   └── res/                   // Resources
└── androidTest/               // Instrumented tests
```

## 2. Material Design 3 Implementation

### 2.1 Design System and Theme

#### Material 3 Theme Configuration
```kotlin
// ui/theme/Theme.kt
@Composable
fun TSMTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    dynamicColor: Boolean = true,
    content: @Composable () -> Unit
) {
    val colorScheme = when {
        dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S -> {
            val context = LocalContext.current
            if (darkTheme) dynamicDarkColorScheme(context) else dynamicLightColorScheme(context)
        }
        darkTheme -> TelegramDarkColorScheme
        else -> TelegramLightColorScheme
    }

    MaterialTheme(
        colorScheme = colorScheme,
        typography = TelegramTypography,
        shapes = TelegramShapes,
        content = content
    )
}

// Telegram-inspired color schemes
private val TelegramLightColorScheme = lightColorScheme(
    primary = Color(0xFF0088CC),           // Telegram blue
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFF54A9EB),
    onPrimaryContainer = Color(0xFF001D36),

    secondary = Color(0xFF4EAA5A),         // Success green
    onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFF8FD99F),
    onSecondaryContainer = Color(0xFF0D2818),

    tertiary = Color(0xFFE53E3E),          // Error red
    onTertiary = Color(0xFFFFFFFF),
    tertiaryContainer = Color(0xFFFFDAD6),
    onTertiaryContainer = Color(0xFF410002),

    error = Color(0xFFBA1A1A),
    errorContainer = Color(0xFFFFDAD6),
    onError = Color(0xFFFFFFFF),
    onErrorContainer = Color(0xFF410002),

    background = Color(0xFFFAFAFA),
    onBackground = Color(0xFF1A1C1E),
    surface = Color(0xFFFFFFFF),
    onSurface = Color(0xFF1A1C1E),
    surfaceVariant = Color(0xFFE7E0EC),
    onSurfaceVariant = Color(0xFF49454F),

    outline = Color(0xFF79747E),
    outlineVariant = Color(0xFFCAC4D0),

    // Custom colors for account status
    surfaceTint = Color(0xFF0088CC),
    inverseSurface = Color(0xFF2F3033),
    inverseOnSurface = Color(0xFFF1F0F4),
    inversePrimary = Color(0xFF54A9EB)
)

private val TelegramDarkColorScheme = darkColorScheme(
    primary = Color(0xFF54A9EB),           // Lighter blue for dark theme
    onPrimary = Color(0xFF003258),
    primaryContainer = Color(0xFF004A77),
    onPrimaryContainer = Color(0xFF9DCDFF),

    secondary = Color(0xFF8FD99F),         // Lighter green
    onSecondary = Color(0xFF1E3B2A),
    secondaryContainer = Color(0xFF344E3F),
    onSecondaryContainer = Color(0xFFA5F5B5),

    tertiary = Color(0xFFFFB4AB),          // Lighter red
    onTertiary = Color(0xFF690005),
    tertiaryContainer = Color(0xFF93000A),
    onTertiaryContainer = Color(0xFFFFDAD6),

    error = Color(0xFFFFB4AB),
    errorContainer = Color(0xFF93000A),
    onError = Color(0xFF690005),
    onErrorContainer = Color(0xFFFFDAD6),

    background = Color(0xFF121212),
    onBackground = Color(0xFFE6E1E5),
    surface = Color(0xFF1E1E1E),
    onSurface = Color(0xFFE6E1E5),
    surfaceVariant = Color(0xFF49454F),
    onSurfaceVariant = Color(0xFFCAC4D0),

    outline = Color(0xFF938F99),
    outlineVariant = Color(0xFF49454F),

    surfaceTint = Color(0xFF54A9EB),
    inverseSurface = Color(0xFFE6E1E5),
    inverseOnSurface = Color(0xFF313033),
    inversePrimary = Color(0xFF0088CC)
)

// Typography scale
private val TelegramTypography = Typography(
    displayLarge = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 57.sp,
        lineHeight = 64.sp,
        letterSpacing = (-0.25).sp
    ),
    displayMedium = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 45.sp,
        lineHeight = 52.sp,
        letterSpacing = 0.sp
    ),
    displaySmall = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 36.sp,
        lineHeight = 44.sp,
        letterSpacing = 0.sp
    ),
    headlineLarge = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 32.sp,
        lineHeight = 40.sp,
        letterSpacing = 0.sp
    ),
    headlineMedium = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 28.sp,
        lineHeight = 36.sp,
        letterSpacing = 0.sp
    ),
    headlineSmall = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 24.sp,
        lineHeight = 32.sp,
        letterSpacing = 0.sp
    ),
    titleLarge = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Medium,
        fontSize = 22.sp,
        lineHeight = 28.sp,
        letterSpacing = 0.sp
    ),
    titleMedium = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Medium,
        fontSize = 16.sp,
        lineHeight = 24.sp,
        letterSpacing = 0.15.sp
    ),
    titleSmall = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Medium,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        letterSpacing = 0.1.sp
    ),
    bodyLarge = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 16.sp,
        lineHeight = 24.sp,
        letterSpacing = 0.5.sp
    ),
    bodyMedium = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        letterSpacing = 0.25.sp
    ),
    bodySmall = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Normal,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        letterSpacing = 0.4.sp
    ),
    labelLarge = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Medium,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        letterSpacing = 0.1.sp
    ),
    labelMedium = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Medium,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        letterSpacing = 0.5.sp
    ),
    labelSmall = TextStyle(
        fontFamily = FontFamily.Default,
        fontWeight = FontWeight.Medium,
        fontSize = 11.sp,
        lineHeight = 16.sp,
        letterSpacing = 0.5.sp
    )
)

// Shape system
private val TelegramShapes = Shapes(
    extraSmall = RoundedCornerShape(4.dp),
    small = RoundedCornerShape(8.dp),
    medium = RoundedCornerShape(12.dp),
    large = RoundedCornerShape(16.dp),
    extraLarge = RoundedCornerShape(28.dp)
)
```

### 2.2 Custom Material 3 Components

#### Enhanced Account Card Component
```kotlin
@Composable
fun TelegramAccountCard(
    account: TelegramAccount,
    modifier: Modifier = Modifier,
    cardStyle: AccountCardStyle = AccountCardStyle.Comfortable,
    isSelected: Boolean = false,
    showQuickActions: Boolean = true,
    onAccountClick: () -> Unit = {},
    onQuickSwitch: () -> Unit = {},
    onFavoriteToggle: () -> Unit = {},
    onArchive: () -> Unit = {}
) {
    val cardElevation = if (isSelected) 8.dp else 2.dp
    val containerColor = if (isSelected) {
        MaterialTheme.colorScheme.primaryContainer
    } else {
        MaterialTheme.colorScheme.surface
    }

    Card(
        modifier = modifier
            .fillMaxWidth()
            .heightIn(min = cardStyle.minHeight)
            .clickable { onAccountClick() },
        elevation = CardDefaults.cardElevation(defaultElevation = cardElevation),
        colors = CardDefaults.cardColors(containerColor = containerColor),
        shape = MaterialTheme.shapes.medium
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(cardStyle.padding),
            verticalAlignment = Alignment.CenterVertically
        ) {
            // Account avatar with status indicator
            AccountAvatarWithStatus(
                account = account,
                size = cardStyle.avatarSize
            )

            Spacer(modifier = Modifier.width(12.dp))

            // Account information
            Column(
                modifier = Modifier.weight(1f)
            ) {
                // Primary info row
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "@${account.username}",
                        style = MaterialTheme.typography.titleMedium,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f)
                    )

                    if (account.unreadCount > 0) {
                        UnreadBadge(count = account.unreadCount)
                    }
                }

                // Secondary info (if not compact)
                if (cardStyle != AccountCardStyle.Compact) {
                    Spacer(modifier = Modifier.height(2.dp))

                    Text(
                        text = account.displayName,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )

                    if (cardStyle == AccountCardStyle.Spacious) {
                        Spacer(modifier = Modifier.height(4.dp))

                        // Activity indicators
                        LazyRow(
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            // Account type chip
                            item {
                                AccountTypeChip(type = account.accountType)
                            }

                            // Security level chip
                            item {
                                SecurityLevelChip(level = account.securityLevel)
                            }

                            // Tags
                            items(account.tags.take(2)) { tag ->
                                TagChip(tag = tag)
                            }
                        }
                    }
                }
            }

            // Quick actions
            if (showQuickActions) {
                Spacer(modifier = Modifier.width(8.dp))

                QuickActionsRow(
                    account = account,
                    onQuickSwitch = onQuickSwitch,
                    onFavoriteToggle = onFavoriteToggle,
                    onArchive = onArchive
                )
            }
        }
    }
}

@Composable
fun AccountAvatarWithStatus(
    account: TelegramAccount,
    size: Dp,
    modifier: Modifier = Modifier
) {
    Box(modifier = modifier) {
        // Main avatar
        AsyncImage(
            model = account.avatarUrl,
            contentDescription = "Avatar for ${account.username}",
            modifier = Modifier
                .size(size)
                .clip(CircleShape),
            placeholder = painterResource(R.drawable.ic_account_placeholder),
            error = painterResource(R.drawable.ic_account_placeholder),
            contentScale = ContentScale.Crop
        )

        // Status indicator
        Box(
            modifier = Modifier
                .size(size * 0.3f)
                .clip(CircleShape)
                .background(getStatusColor(account.status))
                .border(
                    width = 2.dp,
                    color = MaterialTheme.colorScheme.surface,
                    shape = CircleShape
                )
                .align(Alignment.BottomEnd)
        )

        // Security indicator (if YubiKey protected)
        if (account.securityLevel == SecurityLevel.YubiKey) {
            Icon(
                imageVector = Icons.Default.Security,
                contentDescription = "YubiKey protected",
                modifier = Modifier
                    .size(size * 0.3f)
                    .background(
                        MaterialTheme.colorScheme.primary,
                        CircleShape
                    )
                    .padding(2.dp)
                    .align(Alignment.TopEnd),
                tint = MaterialTheme.colorScheme.onPrimary
            )
        }
    }
}

@Composable
fun UnreadBadge(
    count: Int,
    modifier: Modifier = Modifier
) {
    val displayText = if (count > 99) "99+" else count.toString()

    Badge(
        modifier = modifier,
        containerColor = MaterialTheme.colorScheme.error,
        contentColor = MaterialTheme.colorScheme.onError
    ) {
        Text(
            text = displayText,
            style = MaterialTheme.typography.labelSmall,
            fontWeight = FontWeight.Bold
        )
    }
}

// Card style definitions
enum class AccountCardStyle(
    val minHeight: Dp,
    val avatarSize: Dp,
    val padding: PaddingValues
) {
    Compact(
        minHeight = 56.dp,
        avatarSize = 32.dp,
        padding = PaddingValues(horizontal = 16.dp, vertical = 8.dp)
    ),
    Comfortable(
        minHeight = 72.dp,
        avatarSize = 48.dp,
        padding = PaddingValues(horizontal = 16.dp, vertical = 12.dp)
    ),
    Spacious(
        minHeight = 96.dp,
        avatarSize = 56.dp,
        padding = PaddingValues(horizontal = 16.dp, vertical = 16.dp)
    )
}

@Composable
private fun getStatusColor(status: AccountStatus): Color {
    return when (status) {
        AccountStatus.Online -> Color(0xFF4EAA5A)
        AccountStatus.Away -> Color(0xFFFAB23C)
        AccountStatus.Offline -> Color(0xFFE53E3E)
        AccountStatus.Connecting -> MaterialTheme.colorScheme.primary
        AccountStatus.Error -> MaterialTheme.colorScheme.error
    }
}
```

## 3. Screen Layouts and Navigation

### 3.1 Main Navigation Structure

#### Bottom Navigation with Material 3
```kotlin
@Composable
fun TSMMainScreen(
    navController: NavHostController = rememberNavController()
) {
    val navBackStackEntry by navController.currentBackStackEntryAsState()
    val currentDestination = navBackStackEntry?.destination

    Scaffold(
        bottomBar = {
            NavigationBar(
                containerColor = MaterialTheme.colorScheme.surfaceContainer
            ) {
                bottomNavItems.forEach { item ->
                    NavigationBarItem(
                        icon = {
                            Icon(
                                imageVector = item.icon,
                                contentDescription = item.label
                            )
                        },
                        label = {
                            Text(
                                text = item.label,
                                style = MaterialTheme.typography.labelMedium
                            )
                        },
                        selected = currentDestination?.hierarchy?.any {
                            it.route == item.route
                        } == true,
                        onClick = {
                            navController.navigate(item.route) {
                                popUpTo(navController.graph.findStartDestination().id) {
                                    saveState = true
                                }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        colors = NavigationBarItemDefaults.colors(
                            selectedIconColor = MaterialTheme.colorScheme.onPrimaryContainer,
                            selectedTextColor = MaterialTheme.colorScheme.onPrimaryContainer,
                            indicatorColor = MaterialTheme.colorScheme.primaryContainer,
                            unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant,
                            unselectedTextColor = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    )
                }
            }
        }
    ) { innerPadding ->
        NavHost(
            navController = navController,
            startDestination = Screen.Accounts.route,
            modifier = Modifier.padding(innerPadding)
        ) {
            composable(Screen.Accounts.route) {
                AccountsScreen(navController = navController)
            }
            composable(Screen.QuickSwitch.route) {
                QuickSwitchScreen(navController = navController)
            }
            composable(Screen.Search.route) {
                SearchScreen(navController = navController)
            }
            composable(Screen.Settings.route) {
                SettingsScreen(navController = navController)
            }
            composable(Screen.Statistics.route) {
                StatisticsScreen(navController = navController)
            }
        }
    }
}

// Navigation items
private val bottomNavItems = listOf(
    BottomNavItem(
        route = Screen.Accounts.route,
        icon = Icons.Default.AccountBox,
        label = "Accounts"
    ),
    BottomNavItem(
        route = Screen.QuickSwitch.route,
        icon = Icons.Default.SwapHoriz,
        label = "Switch"
    ),
    BottomNavItem(
        route = Screen.Search.route,
        icon = Icons.Default.Search,
        label = "Search"
    ),
    BottomNavItem(
        route = Screen.Statistics.route,
        icon = Icons.Default.Analytics,
        label = "Stats"
    ),
    BottomNavItem(
        route = Screen.Settings.route,
        icon = Icons.Default.Settings,
        label = "Settings"
    )
)

data class BottomNavItem(
    val route: String,
    val icon: ImageVector,
    val label: String
)

sealed class Screen(val route: String) {
    object Accounts : Screen("accounts")
    object QuickSwitch : Screen("quick_switch")
    object Search : Screen("search")
    object Statistics : Screen("statistics")
    object Settings : Screen("settings")
    object AccountDetail : Screen("account_detail/{accountId}") {
        fun createRoute(accountId: String) = "account_detail/$accountId"
    }
}
```

### 3.2 Accounts List Screen

#### Primary Accounts Management Screen
```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AccountsScreen(
    navController: NavController,
    viewModel: AccountsViewModel = hiltViewModel()
) {
    val uiState by viewModel.uiState.collectAsState()
    val accounts = uiState.accounts
    val selectedAccounts = uiState.selectedAccounts
    val isMultiSelectMode = selectedAccounts.isNotEmpty()

    var showFilterSheet by remember { mutableStateOf(false) }
    var showSortSheet by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier.fillMaxSize()
    ) {
        // Top app bar with actions
        TopAppBar(
            title = {
                if (isMultiSelectMode) {
                    Text("${selectedAccounts.size} selected")
                } else {
                    Text("Telegram Accounts")
                }
            },
            navigationIcon = {
                if (isMultiSelectMode) {
                    IconButton(onClick = { viewModel.clearSelection() }) {
                        Icon(Icons.Default.Close, contentDescription = "Clear selection")
                    }
                }
            },
            actions = {
                if (!isMultiSelectMode) {
                    // Filter button
                    IconButton(onClick = { showFilterSheet = true }) {
                        Icon(Icons.Default.FilterList, contentDescription = "Filter")
                    }

                    // Sort button
                    IconButton(onClick = { showSortSheet = true }) {
                        Icon(Icons.Default.Sort, contentDescription = "Sort")
                    }

                    // Search button
                    IconButton(onClick = {
                        navController.navigate(Screen.Search.route)
                    }) {
                        Icon(Icons.Default.Search, contentDescription = "Search")
                    }

                    // More options
                    var showMenu by remember { mutableStateOf(false) }
                    IconButton(onClick = { showMenu = true }) {
                        Icon(Icons.Default.MoreVert, contentDescription = "More options")
                    }

                    DropdownMenu(
                        expanded = showMenu,
                        onDismissRequest = { showMenu = false }
                    ) {
                        DropdownMenuItem(
                            text = { Text("Refresh all") },
                            onClick = {
                                viewModel.refreshAllAccounts()
                                showMenu = false
                            },
                            leadingIcon = {
                                Icon(Icons.Default.Refresh, contentDescription = null)
                            }
                        )
                        DropdownMenuItem(
                            text = { Text("Import accounts") },
                            onClick = {
                                viewModel.importAccounts()
                                showMenu = false
                            },
                            leadingIcon = {
                                Icon(Icons.Default.Upload, contentDescription = null)
                            }
                        )
                        DropdownMenuItem(
                            text = { Text("Export selected") },
                            onClick = {
                                viewModel.exportAccounts()
                                showMenu = false
                            },
                            leadingIcon = {
                                Icon(Icons.Default.Download, contentDescription = null)
                            }
                        )
                    }
                } else {
                    // Bulk action buttons
                    IconButton(onClick = { viewModel.bulkSwitch() }) {
                        Icon(Icons.Default.SwapHoriz, contentDescription = "Bulk switch")
                    }
                    IconButton(onClick = { viewModel.bulkArchive() }) {
                        Icon(Icons.Default.Archive, contentDescription = "Archive")
                    }
                    IconButton(onClick = { viewModel.bulkExport() }) {
                        Icon(Icons.Default.Download, contentDescription = "Export")
                    }
                }
            },
            colors = TopAppBarDefaults.topAppBarColors(
                containerColor = MaterialTheme.colorScheme.surface,
                titleContentColor = MaterialTheme.colorScheme.onSurface
            )
        )

        // Quick stats bar
        if (!isMultiSelectMode && accounts.isNotEmpty()) {
            QuickStatsBar(
                totalAccounts = accounts.size,
                onlineAccounts = accounts.count { it.status == AccountStatus.Online },
                accountsWithUnread = accounts.count { it.unreadCount > 0 },
                totalUnread = accounts.sumOf { it.unreadCount }
            )
        }

        // Main content
        Box(modifier = Modifier.fillMaxSize()) {
            when {
                uiState.isLoading && accounts.isEmpty() -> {
                    LoadingIndicator(
                        modifier = Modifier.align(Alignment.Center)
                    )
                }

                uiState.error != null -> {
                    ErrorMessage(
                        error = uiState.error,
                        onRetry = { viewModel.retry() },
                        modifier = Modifier.align(Alignment.Center)
                    )
                }

                accounts.isEmpty() -> {
                    EmptyStateMessage(
                        title = "No accounts found",
                        subtitle = "Import your Telegram sessions to get started",
                        actionText = "Import Accounts",
                        onAction = { viewModel.importAccounts() },
                        modifier = Modifier.align(Alignment.Center)
                    )
                }

                else -> {
                    AccountsList(
                        accounts = accounts,
                        selectedAccounts = selectedAccounts,
                        viewMode = uiState.viewMode,
                        onAccountClick = { account ->
                            if (isMultiSelectMode) {
                                viewModel.toggleAccountSelection(account.id)
                            } else {
                                navController.navigate(
                                    Screen.AccountDetail.createRoute(account.id)
                                )
                            }
                        },
                        onAccountLongClick = { account ->
                            viewModel.toggleAccountSelection(account.id)
                        },
                        onQuickSwitch = { account ->
                            viewModel.quickSwitchToAccount(account.id)
                        },
                        modifier = Modifier.fillMaxSize()
                    )
                }
            }

            // Floating action button
            if (!isMultiSelectMode) {
                FloatingActionButton(
                    onClick = {
                        navController.navigate(Screen.QuickSwitch.route)
                    },
                    modifier = Modifier
                        .align(Alignment.BottomEnd)
                        .padding(16.dp),
                    containerColor = MaterialTheme.colorScheme.primary
                ) {
                    Icon(
                        Icons.Default.SwapHoriz,
                        contentDescription = "Quick switch",
                        tint = MaterialTheme.colorScheme.onPrimary
                    )
                }
            }
        }
    }

    // Filter bottom sheet
    if (showFilterSheet) {
        FilterBottomSheet(
            currentFilters = uiState.filters,
            onFiltersChanged = { filters ->
                viewModel.updateFilters(filters)
                showFilterSheet = false
            },
            onDismiss = { showFilterSheet = false }
        )
    }

    // Sort bottom sheet
    if (showSortSheet) {
        SortBottomSheet(
            currentSort = uiState.sortOrder,
            onSortChanged = { sortOrder ->
                viewModel.updateSortOrder(sortOrder)
                showSortSheet = false
            },
            onDismiss = { showSortSheet = false }
        )
    }
}

@Composable
fun AccountsList(
    accounts: List<TelegramAccount>,
    selectedAccounts: Set<String>,
    viewMode: ViewMode,
    onAccountClick: (TelegramAccount) -> Unit,
    onAccountLongClick: (TelegramAccount) -> Unit,
    onQuickSwitch: (TelegramAccount) -> Unit,
    modifier: Modifier = Modifier
) {
    when (viewMode) {
        ViewMode.List -> {
            LazyColumn(
                modifier = modifier,
                contentPadding = PaddingValues(vertical = 8.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                items(
                    items = accounts,
                    key = { it.id }
                ) { account ->
                    TelegramAccountCard(
                        account = account,
                        isSelected = selectedAccounts.contains(account.id),
                        cardStyle = AccountCardStyle.Comfortable,
                        onAccountClick = { onAccountClick(account) },
                        onQuickSwitch = { onQuickSwitch(account) },
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp)
                            .combinedClickable(
                                onClick = { onAccountClick(account) },
                                onLongClick = { onAccountLongClick(account) }
                            )
                    )
                }
            }
        }

        ViewMode.Grid -> {
            LazyVerticalGrid(
                columns = GridCells.Adaptive(minSize = 160.dp),
                modifier = modifier,
                contentPadding = PaddingValues(16.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(
                    items = accounts,
                    key = { it.id }
                ) { account ->
                    CompactAccountTile(
                        account = account,
                        isSelected = selectedAccounts.contains(account.id),
                        onAccountClick = { onAccountClick(account) },
                        onAccountLongClick = { onAccountLongClick(account) },
                        onQuickSwitch = { onQuickSwitch(account) }
                    )
                }
            }
        }
    }
}

@Composable
fun QuickStatsBar(
    totalAccounts: Int,
    onlineAccounts: Int,
    accountsWithUnread: Int,
    totalUnread: Int,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 8.dp),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.primaryContainer
        )
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.SpaceAround
        ) {
            StatItem(
                value = totalAccounts.toString(),
                label = "Total",
                icon = Icons.Default.AccountBox
            )

            StatItem(
                value = onlineAccounts.toString(),
                label = "Online",
                icon = Icons.Default.Circle,
                iconTint = Color(0xFF4EAA5A)
            )

            StatItem(
                value = accountsWithUnread.toString(),
                label = "Unread",
                icon = Icons.Default.Notifications,
                iconTint = MaterialTheme.colorScheme.error
            )

            StatItem(
                value = totalUnread.toString(),
                label = "Messages",
                icon = Icons.Default.Message
            )
        }
    }
}

@Composable
private fun StatItem(
    value: String,
    label: String,
    icon: ImageVector,
    iconTint: Color = MaterialTheme.colorScheme.onPrimaryContainer
) {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Icon(
            imageVector = icon,
            contentDescription = null,
            tint = iconTint,
            modifier = Modifier.size(20.dp)
        )

        Spacer(modifier = Modifier.height(4.dp))

        Text(
            text = value,
            style = MaterialTheme.typography.titleMedium,
            color = MaterialTheme.colorScheme.onPrimaryContainer
        )

        Text(
            text = label,
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onPrimaryContainer.copy(alpha = 0.7f)
        )
    }
}
```

## 4. Gesture-Based Interactions

### 4.1 Swipe Gestures Implementation

#### Advanced Swipe-to-Action System
```kotlin
@Composable
fun SwipeToActionAccountCard(
    account: TelegramAccount,
    modifier: Modifier = Modifier,
    onSwitch: () -> Unit = {},
    onFavorite: () -> Unit = {},
    onArchive: () -> Unit = {},
    onDelete: () -> Unit = {}
) {
    val swipeThreshold = 0.25f
    val swipeableState = rememberSwipeableState(
        initialValue = SwipeValue.Center,
        confirmStateChange = { newValue ->
            when (newValue) {
                SwipeValue.Left -> {
                    onArchive()
                    true
                }
                SwipeValue.Right -> {
                    onFavorite()
                    true
                }
                else -> true
            }
        }
    )

    val anchors = mapOf(
        -LocalConfiguration.current.screenWidthDp.dp.value * 0.3f to SwipeValue.Left,
        0f to SwipeValue.Center,
        LocalConfiguration.current.screenWidthDp.dp.value * 0.3f to SwipeValue.Right
    )

    Box(
        modifier = modifier
            .fillMaxWidth()
            .swipeable(
                state = swipeableState,
                anchors = anchors,
                thresholds = { _, _ -> FractionalThreshold(swipeThreshold) },
                orientation = Orientation.Horizontal
            )
    ) {
        // Background actions
        SwipeActionBackground(
            swipeProgress = swipeableState.progress,
            swipeDirection = when {
                swipeableState.offset.value > 0 -> SwipeDirection.Right
                swipeableState.offset.value < 0 -> SwipeDirection.Left
                else -> SwipeDirection.None
            }
        )

        // Main card content
        TelegramAccountCard(
            account = account,
            modifier = Modifier
                .offset(x = swipeableState.offset.value.dp)
                .fillMaxWidth(),
            onAccountClick = onSwitch,
            onQuickSwitch = onSwitch
        )
    }

    // Auto-reset after action
    LaunchedEffect(swipeableState.currentValue) {
        if (swipeableState.currentValue != SwipeValue.Center) {
            delay(300) // Brief pause to show action feedback
            swipeableState.animateTo(SwipeValue.Center)
        }
    }
}

@Composable
private fun SwipeActionBackground(
    swipeProgress: SwipeProgress<SwipeValue>,
    swipeDirection: SwipeDirection
) {
    val backgroundColor = when (swipeDirection) {
        SwipeDirection.Left -> MaterialTheme.colorScheme.errorContainer
        SwipeDirection.Right -> MaterialTheme.colorScheme.primaryContainer
        SwipeDirection.None -> Color.Transparent
    }

    val iconColor = when (swipeDirection) {
        SwipeDirection.Left -> MaterialTheme.colorScheme.onErrorContainer
        SwipeDirection.Right -> MaterialTheme.colorScheme.onPrimaryContainer
        SwipeDirection.None -> Color.Transparent
    }

    val icon = when (swipeDirection) {
        SwipeDirection.Left -> Icons.Default.Archive
        SwipeDirection.Right -> Icons.Default.Star
        SwipeDirection.None -> Icons.Default.Circle
    }

    val actionText = when (swipeDirection) {
        SwipeDirection.Left -> "Archive"
        SwipeDirection.Right -> "Favorite"
        SwipeDirection.None -> ""
    }

    Row(
        modifier = Modifier
            .fillMaxSize()
            .background(backgroundColor)
            .padding(horizontal = 24.dp),
        horizontalArrangement = if (swipeDirection == SwipeDirection.Left) {
            Arrangement.End
        } else {
            Arrangement.Start
        },
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (swipeDirection != SwipeDirection.None) {
            Icon(
                imageVector = icon,
                contentDescription = actionText,
                tint = iconColor,
                modifier = Modifier.size(24.dp)
            )

            Spacer(modifier = Modifier.width(8.dp))

            Text(
                text = actionText,
                color = iconColor,
                style = MaterialTheme.typography.labelMedium,
                fontWeight = FontWeight.Medium
            )
        }
    }
}

enum class SwipeValue { Left, Center, Right }
enum class SwipeDirection { Left, Right, None }
```

### 4.2 Pull-to-Refresh Implementation

#### Material 3 Pull-to-Refresh
```kotlin
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PullToRefreshAccountsList(
    accounts: List<TelegramAccount>,
    isRefreshing: Boolean,
    onRefresh: () -> Unit,
    modifier: Modifier = Modifier
) {
    val pullToRefreshState = rememberPullToRefreshState()

    if (pullToRefreshState.isRefreshing) {
        LaunchedEffect(true) {
            onRefresh()
        }
    }

    LaunchedEffect(isRefreshing) {
        if (isRefreshing) {
            pullToRefreshState.startRefresh()
        } else {
            pullToRefreshState.endRefresh()
        }
    }

    Box(
        modifier = modifier
            .nestedScroll(pullToRefreshState.nestedScrollConnection)
    ) {
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp)
        ) {
            items(
                items = accounts,
                key = { it.id }
            ) { account ->
                TelegramAccountCard(
                    account = account,
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp)
                )
            }
        }

        if (pullToRefreshState.isRefreshing) {
            LinearProgressIndicator(
                modifier = Modifier.fillMaxWidth(),
                color = MaterialTheme.colorScheme.primary
            )
        } else {
            PullToRefreshContainer(
                modifier = Modifier.align(Alignment.TopCenter),
                state = pullToRefreshState,
                containerColor = MaterialTheme.colorScheme.primaryContainer,
                contentColor = MaterialTheme.colorScheme.onPrimaryContainer
            )
        }
    }
}
```

## 5. Performance Optimizations

### 5.1 LazyColumn Optimizations

#### High-Performance List Rendering
```kotlin
@Composable
fun OptimizedAccountsList(
    accounts: List<TelegramAccount>,
    modifier: Modifier = Modifier
) {
    val listState = rememberLazyListState()

    LazyColumn(
        state = listState,
        modifier = modifier,
        contentPadding = PaddingValues(vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        items(
            items = accounts,
            key = { account -> account.id }, // Stable key for better performance
            contentType = { account -> account.accountType } // Content type for recycling
        ) { account ->
            // Memoized card component
            key(account.id) {
                MemoizedAccountCard(
                    account = account,
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp)
                        .animateItemPlacement() // Smooth reordering animations
                )
            }
        }
    }

    // Prefetch next items for smooth scrolling
    LaunchedEffect(listState) {
        snapshotFlow { listState.layoutInfo.visibleItemsInfo.lastOrNull()?.index }
            .collect { lastVisibleIndex ->
                if (lastVisibleIndex != null && lastVisibleIndex >= accounts.size - 5) {
                    // Load more items if approaching end
                    // viewModel.loadMoreAccounts()
                }
            }
    }
}

@Composable
private fun MemoizedAccountCard(
    account: TelegramAccount,
    modifier: Modifier = Modifier
) {
    // Memoize expensive computations
    val statusColor by remember(account.status) {
        derivedStateOf { getStatusColor(account.status) }
    }

    val unreadBadgeVisible by remember(account.unreadCount) {
        derivedStateOf { account.unreadCount > 0 }
    }

    TelegramAccountCard(
        account = account,
        modifier = modifier,
        // Pass memoized values to avoid recomposition
        statusColor = statusColor,
        showUnreadBadge = unreadBadgeVisible
    )
}
```

### 5.2 Image Loading Optimization

#### Coil Integration with Caching
```kotlin
@Composable
fun OptimizedAccountAvatar(
    avatarUrl: String?,
    username: String,
    size: Dp,
    modifier: Modifier = Modifier
) {
    val imageRequest = remember(avatarUrl, size) {
        ImageRequest.Builder(LocalContext.current)
            .data(avatarUrl)
            .size(size.value.toInt()) // Resize to exact needed size
            .memoryCacheKey("avatar_${username}_${size.value}")
            .diskCacheKey("avatar_${username}")
            .crossfade(true)
            .placeholder(R.drawable.ic_account_placeholder)
            .error(R.drawable.ic_account_placeholder)
            .build()
    }

    AsyncImage(
        model = imageRequest,
        contentDescription = "Avatar for $username",
        modifier = modifier
            .size(size)
            .clip(CircleShape),
        contentScale = ContentScale.Crop
    )
}

// Configure Coil for optimal performance
class TSMApplication : Application(), ImageLoaderFactory {
    override fun newImageLoader(): ImageLoader {
        return ImageLoader.Builder(this)
            .memoryCache {
                MemoryCache.Builder(this)
                    .maxSizePercent(0.25) // Use 25% of available memory
                    .build()
            }
            .diskCache {
                DiskCache.Builder()
                    .directory(cacheDir.resolve("image_cache"))
                    .maxSizeBytes(50 * 1024 * 1024) // 50MB disk cache
                    .build()
            }
            .respectCacheHeaders(false) // Cache aggressively for avatars
            .build()
    }
}
```

## 6. Responsive Design and Screen Sizes

### 6.1 Adaptive Layouts

#### Screen Size-Aware Components
```kotlin
@Composable
fun AdaptiveAccountsScreen() {
    val windowSizeClass = calculateWindowSizeClass(LocalContext.current as Activity)

    when (windowSizeClass.widthSizeClass) {
        WindowWidthSizeClass.Compact -> {
            // Phone layout
            CompactAccountsLayout()
        }
        WindowWidthSizeClass.Medium -> {
            // Large phone/small tablet layout
            MediumAccountsLayout()
        }
        WindowWidthSizeClass.Expanded -> {
            // Tablet/foldable layout
            ExpandedAccountsLayout()
        }
    }
}

@Composable
private fun CompactAccountsLayout() {
    // Single column list for phones
    Column {
        // Standard phone layout with bottom navigation
        AccountsList(
            viewMode = ViewMode.List,
            cardStyle = AccountCardStyle.Comfortable
        )
    }
}

@Composable
private fun MediumAccountsLayout() {
    // Two-column grid for larger phones
    LazyVerticalGrid(
        columns = GridCells.Fixed(2),
        contentPadding = PaddingValues(16.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        items(accounts) { account ->
            TelegramAccountCard(
                account = account,
                cardStyle = AccountCardStyle.Compact
            )
        }
    }
}

@Composable
private fun ExpandedAccountsLayout() {
    // Master-detail layout for tablets
    Row {
        // Accounts list (40% width)
        Box(
            modifier = Modifier
                .weight(0.4f)
                .fillMaxHeight()
        ) {
            AccountsList(
                viewMode = ViewMode.List,
                cardStyle = AccountCardStyle.Compact
            )
        }

        // Divider
        VerticalDivider()

        // Account details (60% width)
        Box(
            modifier = Modifier
                .weight(0.6f)
                .fillMaxHeight()
        ) {
            AccountDetailPane()
        }
    }
}
```

### 6.2 Foldable Device Support

#### Foldable-Aware Layouts
```kotlin
@Composable
fun FoldableAwareAccountsScreen() {
    val windowLayoutInfo = WindowInfoTracker.getOrCreate(LocalContext.current)
        .windowLayoutInfo(LocalContext.current as Activity)
        .collectAsState(initial = WindowLayoutInfo(emptyList()))

    val foldingFeature = windowLayoutInfo.value.displayFeatures
        .filterIsInstance<FoldingFeature>()
        .firstOrNull()

    when {
        foldingFeature?.isSeparating == true -> {
            // Device is folded with separating hinge
            FoldedLayout(foldingFeature = foldingFeature)
        }
        foldingFeature?.state == FoldingFeature.State.FLAT -> {
            // Device is unfolded (book mode)
            UnfoldedLayout()
        }
        else -> {
            // Regular single screen layout
            StandardLayout()
        }
    }
}

@Composable
private fun FoldedLayout(foldingFeature: FoldingFeature) {
    // Adapt layout based on fold orientation
    if (foldingFeature.orientation == FoldingFeature.Orientation.VERTICAL) {
        // Book fold - use dual-pane layout
        Row {
            Box(modifier = Modifier.weight(1f)) {
                AccountsList(showQuickActions = false)
            }
            Box(modifier = Modifier.weight(1f)) {
                QuickSwitchPanel()
            }
        }
    } else {
        // Horizontal fold - stack vertically
        Column {
            Box(modifier = Modifier.weight(1f)) {
                AccountsList(cardStyle = AccountCardStyle.Compact)
            }
            Box(modifier = Modifier.weight(1f)) {
                AccountStatistics()
            }
        }
    }
}
```

## 7. Security Integration

### 7.1 Biometric Authentication

#### Fingerprint and Face Unlock
```kotlin
class BiometricAuthManager @Inject constructor(
    private val context: Context
) {
    private val biometricPrompt by lazy {
        BiometricManager.from(context)
    }

    fun canAuthenticate(): BiometricAuthStatus {
        return when (biometricPrompt.canAuthenticate(BIOMETRIC_STRONG)) {
            BiometricManager.BIOMETRIC_SUCCESS -> BiometricAuthStatus.Available
            BiometricManager.BIOMETRIC_ERROR_NO_HARDWARE -> BiometricAuthStatus.NotAvailable
            BiometricManager.BIOMETRIC_ERROR_HW_UNAVAILABLE -> BiometricAuthStatus.Unavailable
            BiometricManager.BIOMETRIC_ERROR_NONE_ENROLLED -> BiometricAuthStatus.NotEnrolled
            else -> BiometricAuthStatus.Unknown
        }
    }

    suspend fun authenticate(
        activity: FragmentActivity,
        title: String,
        subtitle: String,
        negativeButtonText: String = "Cancel"
    ): BiometricAuthResult = suspendCoroutine { continuation ->
        val biometricPrompt = BiometricPrompt(
            activity,
            ContextCompat.getMainExecutor(context),
            object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                    continuation.resume(BiometricAuthResult.Success)
                }

                override fun onAuthenticationError(errorCode: Int, errString: CharSequence) {
                    continuation.resume(BiometricAuthResult.Error(errString.toString()))
                }

                override fun onAuthenticationFailed() {
                    continuation.resume(BiometricAuthResult.Failed)
                }
            }
        )

        val promptInfo = BiometricPrompt.PromptInfo.Builder()
            .setTitle(title)
            .setSubtitle(subtitle)
            .setNegativeButtonText(negativeButtonText)
            .setAllowedAuthenticators(BIOMETRIC_STRONG)
            .build()

        biometricPrompt.authenticate(promptInfo)
    }
}

@Composable
fun BiometricProtectedAccountCard(
    account: TelegramAccount,
    biometricAuthManager: BiometricAuthManager,
    onAuthenticationSuccess: () -> Unit
) {
    val context = LocalContext.current
    val activity = context as? FragmentActivity

    var isAuthenticated by remember { mutableStateOf(false) }
    var authenticationInProgress by remember { mutableStateOf(false) }

    if (account.securityLevel == SecurityLevel.Biometric && !isAuthenticated) {
        // Show locked state
        LockedAccountCard(
            account = account,
            onUnlockRequest = {
                if (activity != null && !authenticationInProgress) {
                    authenticationInProgress = true

                    // Launch biometric authentication
                    CoroutineScope(Dispatchers.Main).launch {
                        val result = biometricAuthManager.authenticate(
                            activity = activity,
                            title = "Unlock Account",
                            subtitle = "Use your fingerprint to access @${account.username}"
                        )

                        authenticationInProgress = false

                        when (result) {
                            is BiometricAuthResult.Success -> {
                                isAuthenticated = true
                                onAuthenticationSuccess()
                            }
                            is BiometricAuthResult.Error -> {
                                // Show error message
                            }
                            is BiometricAuthResult.Failed -> {
                                // Show failure message
                            }
                        }
                    }
                }
            }
        )
    } else {
        // Show normal account card
        TelegramAccountCard(account = account)
    }
}

@Composable
private fun LockedAccountCard(
    account: TelegramAccount,
    onUnlockRequest: () -> Unit
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .height(80.dp)
            .clickable { onUnlockRequest() },
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant
        )
    ) {
        Row(
            modifier = Modifier
                .fillMaxSize()
                .padding(16.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = Icons.Default.Lock,
                contentDescription = "Locked account",
                modifier = Modifier.size(40.dp),
                tint = MaterialTheme.colorScheme.onSurfaceVariant
            )

            Spacer(modifier = Modifier.width(16.dp))

            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = "@${account.username}",
                    style = MaterialTheme.typography.titleMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Text(
                    text = "Tap to unlock with biometric",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.7f)
                )
            }

            Icon(
                imageVector = Icons.Default.Fingerprint,
                contentDescription = "Biometric unlock",
                modifier = Modifier.size(24.dp),
                tint = MaterialTheme.colorScheme.primary
            )
        }
    }
}

enum class BiometricAuthStatus {
    Available, NotAvailable, Unavailable, NotEnrolled, Unknown
}

sealed class BiometricAuthResult {
    object Success : BiometricAuthResult()
    data class Error(val message: String) : BiometricAuthResult()
    object Failed : BiometricAuthResult()
}
```

## 8. Error Handling and User Feedback

### 8.1 Error States and Recovery

#### Comprehensive Error Handling UI
```kotlin
@Composable
fun ErrorHandlingAccountsScreen(
    viewModel: AccountsViewModel = hiltViewModel()
) {
    val uiState by viewModel.uiState.collectAsState()

    when {
        uiState.isLoading -> {
            LoadingState()
        }

        uiState.error != null -> {
            ErrorState(
                error = uiState.error,
                onRetry = { viewModel.retry() },
                onDismiss = { viewModel.dismissError() }
            )
        }

        uiState.accounts.isEmpty() -> {
            EmptyState(
                onImportAccounts = { viewModel.importAccounts() }
            )
        }

        else -> {
            AccountsContent(
                accounts = uiState.accounts,
                onAccountClick = { account ->
                    viewModel.selectAccount(account.id)
                }
            )
        }
    }

    // Handle specific error types with appropriate UI
    uiState.error?.let { error ->
        when (error) {
            is NetworkError -> {
                NetworkErrorSnackbar(
                    error = error,
                    onRetry = { viewModel.retry() }
                )
            }

            is AuthenticationError -> {
                AuthenticationErrorDialog(
                    error = error,
                    onReauthenticate = { viewModel.reauthenticate() },
                    onDismiss = { viewModel.dismissError() }
                )
            }

            is SessionCorruptedError -> {
                SessionCorruptedDialog(
                    error = error,
                    onRestore = { viewModel.restoreFromBackup(error.sessionId) },
                    onDelete = { viewModel.deleteCorruptedSession(error.sessionId) },
                    onDismiss = { viewModel.dismissError() }
                )
            }
        }
    }
}

@Composable
fun ErrorState(
    error: TSMError,
    onRetry: () -> Unit,
    onDismiss: () -> Unit,
    modifier: Modifier = Modifier
) {
    Column(
        modifier = modifier
            .fillMaxSize()
            .padding(32.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center
    ) {
        // Error icon
        Icon(
            imageVector = getErrorIcon(error),
            contentDescription = null,
            modifier = Modifier.size(64.dp),
            tint = MaterialTheme.colorScheme.error
        )

        Spacer(modifier = Modifier.height(16.dp))

        // Error title
        Text(
            text = getErrorTitle(error),
            style = MaterialTheme.typography.headlineSmall,
            color = MaterialTheme.colorScheme.onSurface,
            textAlign = TextAlign.Center
        )

        Spacer(modifier = Modifier.height(8.dp))

        // Error message
        Text(
            text = getErrorMessage(error),
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center
        )

        Spacer(modifier = Modifier.height(24.dp))

        // Action buttons
        Row(
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            OutlinedButton(
                onClick = onDismiss
            ) {
                Text("Dismiss")
            }

            Button(
                onClick = onRetry,
                colors = ButtonDefaults.buttonColors(
                    containerColor = MaterialTheme.colorScheme.primary
                )
            ) {
                Icon(
                    imageVector = Icons.Default.Refresh,
                    contentDescription = null,
                    modifier = Modifier.size(18.dp)
                )
                Spacer(modifier = Modifier.width(8.dp))
                Text("Retry")
            }
        }

        // Technical details (expandable)
        var showDetails by remember { mutableStateOf(false) }

        Spacer(modifier = Modifier.height(16.dp))

        TextButton(
            onClick = { showDetails = !showDetails }
        ) {
            Text("Technical details")
            Icon(
                imageVector = if (showDetails) Icons.Default.ExpandLess else Icons.Default.ExpandMore,
                contentDescription = null
            )
        }

        if (showDetails) {
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(top = 8.dp),
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.surfaceVariant
                )
            ) {
                SelectionContainer {
                    Text(
                        text = error.technicalDetails ?: "No additional details available",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.padding(16.dp)
                    )
                }
            }
        }
    }
}

@Composable
fun NetworkErrorSnackbar(
    error: NetworkError,
    onRetry: () -> Unit,
    modifier: Modifier = Modifier
) {
    val snackbarHostState = remember { SnackbarHostState() }

    LaunchedEffect(error) {
        val result = snackbarHostState.showSnackbar(
            message = "Network connection failed",
            actionLabel = "Retry",
            duration = SnackbarDuration.Indefinite
        )

        if (result == SnackbarResult.ActionPerformed) {
            onRetry()
        }
    }

    SnackbarHost(
        hostState = snackbarHostState,
        modifier = modifier
    ) { snackbarData ->
        Snackbar(
            snackbarData = snackbarData,
            containerColor = MaterialTheme.colorScheme.errorContainer,
            contentColor = MaterialTheme.colorScheme.onErrorContainer,
            actionColor = MaterialTheme.colorScheme.error
        )
    }
}

// Error type utilities
private fun getErrorIcon(error: TSMError): ImageVector {
    return when (error) {
        is NetworkError -> Icons.Default.CloudOff
        is AuthenticationError -> Icons.Default.Lock
        is SessionCorruptedError -> Icons.Default.Warning
        is StorageError -> Icons.Default.Storage
        else -> Icons.Default.Error
    }
}

private fun getErrorTitle(error: TSMError): String {
    return when (error) {
        is NetworkError -> "Connection Problem"
        is AuthenticationError -> "Authentication Required"
        is SessionCorruptedError -> "Session Corrupted"
        is StorageError -> "Storage Error"
        else -> "Something Went Wrong"
    }
}

private fun getErrorMessage(error: TSMError): String {
    return when (error) {
        is NetworkError -> "Please check your internet connection and try again."
        is AuthenticationError -> "Your session has expired. Please authenticate again."
        is SessionCorruptedError -> "The session file appears to be corrupted. You can restore from backup or re-import."
        is StorageError -> "There was a problem accessing local storage. Please check available space."
        else -> error.message ?: "An unexpected error occurred. Please try again."
    }
}
```

This comprehensive Android UI specification provides a complete foundation for building a high-quality, Material 3-compliant Telegram session management application with optimal performance, security, and user experience on Android devices.