# Error Handling and Feedback Systems for TSM Telegram Integration

## Overview

This document defines comprehensive error handling and user feedback systems for TSM Phase 5 Telegram integration. The design focuses on graceful error recovery, informative user feedback, proactive error prevention, and maintaining user confidence during system failures across desktop and mobile platforms.

## 1. Error Classification and Taxonomy

### 1.1 Error Categories

#### Primary Error Types
```typescript
enum ErrorCategory {
  // Network and connectivity
  NETWORK = 'network',
  CONNECTIVITY = 'connectivity',
  TIMEOUT = 'timeout',

  // Authentication and security
  AUTHENTICATION = 'authentication',
  AUTHORIZATION = 'authorization',
  SESSION_EXPIRED = 'session_expired',
  YUBIKEY = 'yubikey',
  BIOMETRIC = 'biometric',

  // Data and storage
  CORRUPTION = 'corruption',
  STORAGE_FULL = 'storage_full',
  FILE_NOT_FOUND = 'file_not_found',
  BACKUP_FAILED = 'backup_failed',

  // Application and system
  CRASH = 'crash',
  MEMORY_ERROR = 'memory_error',
  PERMISSION_DENIED = 'permission_denied',
  INVALID_INPUT = 'invalid_input',

  // Telegram-specific
  TELEGRAM_API = 'telegram_api',
  SESSION_INVALID = 'session_invalid',
  ACCOUNT_BANNED = 'account_banned',
  RATE_LIMITED = 'rate_limited',

  // Unknown and unexpected
  UNKNOWN = 'unknown',
  SYSTEM_ERROR = 'system_error'
}

interface TSMError {
  id: string;
  category: ErrorCategory;
  severity: ErrorSeverity;
  title: string;
  message: string;
  technicalDetails?: string;
  timestamp: Date;
  context: ErrorContext;
  isRecoverable: boolean;
  recoveryActions: RecoveryAction[];
  userActions: UserAction[];
  metadata: Record<string, any>;
}

enum ErrorSeverity {
  LOW = 'low',           // Minor issues, non-blocking
  MEDIUM = 'medium',     // Moderate impact, some functionality affected
  HIGH = 'high',         // Significant impact, major functionality affected
  CRITICAL = 'critical'  // System failure, immediate attention required
}

interface ErrorContext {
  accountId?: string;
  sessionId?: string;
  operation: string;
  userAgent: string;
  platform: 'desktop' | 'mobile';
  version: string;
  stackTrace?: string;
  previousErrors?: string[];
}
```

### 1.2 Recovery Action Framework

#### Automated Recovery Actions
```typescript
interface RecoveryAction {
  id: string;
  type: RecoveryActionType;
  description: string;
  isAutomatic: boolean;
  priority: number;
  estimatedTime: number; // milliseconds
  prerequisites?: string[];
  execute: (context: ErrorContext) => Promise<RecoveryResult>;
}

enum RecoveryActionType {
  RETRY = 'retry',
  FALLBACK = 'fallback',
  REPAIR = 'repair',
  RESTORE = 'restore',
  RECREATE = 'recreate',
  ESCALATE = 'escalate'
}

interface RecoveryResult {
  success: boolean;
  message: string;
  nextAction?: RecoveryAction;
  userNotification?: UserNotification;
}

// Automated recovery strategies
const RECOVERY_STRATEGIES: Record<ErrorCategory, RecoveryAction[]> = {
  [ErrorCategory.NETWORK]: [
    {
      id: 'network_retry',
      type: RecoveryActionType.RETRY,
      description: 'Retry network operation with exponential backoff',
      isAutomatic: true,
      priority: 1,
      estimatedTime: 5000,
      execute: async (context) => {
        return await retryWithBackoff(context.operation, {
          maxRetries: 3,
          baseDelay: 1000,
          maxDelay: 10000
        });
      }
    },
    {
      id: 'network_fallback',
      type: RecoveryActionType.FALLBACK,
      description: 'Use cached data while retrying connection',
      isAutomatic: true,
      priority: 2,
      estimatedTime: 100,
      execute: async (context) => {
        return await useCachedData(context.sessionId);
      }
    }
  ],

  [ErrorCategory.SESSION_INVALID]: [
    {
      id: 'session_refresh',
      type: RecoveryActionType.REPAIR,
      description: 'Attempt to refresh session token',
      isAutomatic: true,
      priority: 1,
      estimatedTime: 2000,
      execute: async (context) => {
        return await refreshSessionToken(context.sessionId);
      }
    },
    {
      id: 'session_recreate',
      type: RecoveryActionType.RECREATE,
      description: 'Create new session from stored credentials',
      isAutomatic: false, // Requires user consent
      priority: 2,
      estimatedTime: 30000,
      execute: async (context) => {
        return await recreateSession(context.accountId);
      }
    }
  ],

  [ErrorCategory.CORRUPTION]: [
    {
      id: 'corruption_restore_backup',
      type: RecoveryActionType.RESTORE,
      description: 'Restore from most recent backup',
      isAutomatic: false,
      priority: 1,
      estimatedTime: 15000,
      execute: async (context) => {
        return await restoreFromBackup(context.sessionId, 'latest');
      }
    },
    {
      id: 'corruption_repair_file',
      type: RecoveryActionType.REPAIR,
      description: 'Attempt to repair corrupted file',
      isAutomatic: true,
      priority: 2,
      estimatedTime: 5000,
      execute: async (context) => {
        return await repairCorruptedFile(context.sessionId);
      }
    }
  ]
};
```

## 2. User Interface Error States

### 2.1 Desktop Error Display Components

#### Error Dialog System
```typescript
interface ErrorDialogProps {
  error: TSMError;
  onRetry?: () => void;
  onDismiss?: () => void;
  onReport?: () => void;
  customActions?: ErrorAction[];
}

const ErrorDialog: React.FC<ErrorDialogProps> = ({
  error,
  onRetry,
  onDismiss,
  onReport,
  customActions = []
}) => {
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);
  const [isReporting, setIsReporting] = useState(false);

  const getSeverityIcon = (severity: ErrorSeverity) => {
    switch (severity) {
      case ErrorSeverity.LOW: return '💙';
      case ErrorSeverity.MEDIUM: return '⚠️';
      case ErrorSeverity.HIGH: return '🔴';
      case ErrorSeverity.CRITICAL: return '🚨';
      default: return '❓';
    }
  };

  const getSeverityColor = (severity: ErrorSeverity) => {
    switch (severity) {
      case ErrorSeverity.LOW: return '#2196F3';
      case ErrorSeverity.MEDIUM: return '#FF9800';
      case ErrorSeverity.HIGH: return '#F44336';
      case ErrorSeverity.CRITICAL: return '#D32F2F';
      default: return '#757575';
    }
  };

  return (
    <Modal
      isOpen={true}
      onClose={onDismiss}
      className="error-dialog"
      overlayClassName="error-dialog-overlay"
    >
      <ErrorDialogContainer>
        <ErrorHeader severity={error.severity}>
          <SeverityIcon>{getSeverityIcon(error.severity)}</SeverityIcon>
          <ErrorTitle>{error.title}</ErrorTitle>
          <CloseButton onClick={onDismiss}>✕</CloseButton>
        </ErrorHeader>

        <ErrorContent>
          <ErrorMessage>{error.message}</ErrorMessage>

          {error.context.accountId && (
            <ContextInfo>
              <ContextLabel>Affected Account:</ContextLabel>
              <ContextValue>@{getAccountUsername(error.context.accountId)}</ContextValue>
            </ContextInfo>
          )}

          <ErrorTimestamp>
            Occurred at {formatDateTime(error.timestamp)}
          </ErrorTimestamp>

          {/* Technical details toggle */}
          <TechnicalDetailsToggle>
            <ToggleButton
              onClick={() => setShowTechnicalDetails(!showTechnicalDetails)}
            >
              {showTechnicalDetails ? '▼' : '▶'} Technical Details
            </ToggleButton>
          </TechnicalDetailsToggle>

          {showTechnicalDetails && (
            <TechnicalDetails>
              <DetailItem>
                <DetailLabel>Error ID:</DetailLabel>
                <DetailValue>{error.id}</DetailValue>
              </DetailItem>
              <DetailItem>
                <DetailLabel>Category:</DetailLabel>
                <DetailValue>{error.category}</DetailValue>
              </DetailItem>
              <DetailItem>
                <DetailLabel>Operation:</DetailLabel>
                <DetailValue>{error.context.operation}</DetailValue>
              </DetailItem>
              {error.technicalDetails && (
                <DetailItem>
                  <DetailLabel>Details:</DetailLabel>
                  <DetailValue>
                    <pre>{error.technicalDetails}</pre>
                  </DetailValue>
                </DetailItem>
              )}
            </TechnicalDetails>
          )}
        </ErrorContent>

        <ErrorActions>
          {/* Custom actions */}
          {customActions.map((action, index) => (
            <ActionButton
              key={index}
              variant={action.variant || 'secondary'}
              onClick={action.onClick}
              disabled={action.disabled}
            >
              {action.icon && <ActionIcon>{action.icon}</ActionIcon>}
              {action.label}
            </ActionButton>
          ))}

          {/* Standard actions */}
          {onRetry && error.isRecoverable && (
            <ActionButton variant="primary" onClick={onRetry}>
              🔄 Try Again
            </ActionButton>
          )}

          {onReport && (
            <ActionButton
              variant="secondary"
              onClick={async () => {
                setIsReporting(true);
                await onReport();
                setIsReporting(false);
              }}
              disabled={isReporting}
            >
              {isReporting ? '📤 Reporting...' : '📨 Report Issue'}
            </ActionButton>
          )}

          <ActionButton variant="outline" onClick={onDismiss}>
            Dismiss
          </ActionButton>
        </ErrorActions>
      </ErrorDialogContainer>
    </Modal>
  );
};

// Usage examples
const NetworkErrorDialog = ({ error, onRetry, onDismiss }) => (
  <ErrorDialog
    error={error}
    onRetry={onRetry}
    onDismiss={onDismiss}
    customActions={[
      {
        label: 'Check Connection',
        icon: '🌐',
        onClick: () => window.open('https://networkcheck.tools'),
        variant: 'secondary'
      },
      {
        label: 'Offline Mode',
        icon: '📱',
        onClick: () => enableOfflineMode(),
        variant: 'outline'
      }
    ]}
  />
);

const AuthenticationErrorDialog = ({ error, onDismiss }) => (
  <ErrorDialog
    error={error}
    onDismiss={onDismiss}
    customActions={[
      {
        label: 'Re-authenticate',
        icon: '🔐',
        onClick: () => showLoginDialog(),
        variant: 'primary'
      },
      {
        label: 'Use YubiKey',
        icon: '🔑',
        onClick: () => authenticateWithYubiKey(),
        variant: 'secondary'
      }
    ]}
  />
);
```

#### In-line Error States
```typescript
const InlineErrorComponent: React.FC<{
  error: TSMError;
  compact?: boolean;
  showActions?: boolean;
}> = ({ error, compact = false, showActions = true }) => {
  return (
    <InlineErrorContainer severity={error.severity} compact={compact}>
      <ErrorIconContainer>
        <ErrorIcon severity={error.severity}>
          {getErrorIcon(error.category)}
        </ErrorIcon>
      </ErrorIconContainer>

      <ErrorMessageContainer>
        <ErrorTitle compact={compact}>{error.title}</ErrorTitle>
        {!compact && (
          <ErrorDescription>{error.message}</ErrorDescription>
        )}
      </ErrorMessageContainer>

      {showActions && (
        <ErrorActionsContainer>
          {error.isRecoverable && (
            <InlineActionButton onClick={() => retryOperation(error)}>
              🔄
            </InlineActionButton>
          )}
          <InlineActionButton onClick={() => dismissError(error.id)}>
            ✕
          </InlineActionButton>
        </ErrorActionsContainer>
      )}
    </InlineErrorContainer>
  );
};

// Error states for specific contexts
const AccountCardErrorState: React.FC<{
  account: TelegramAccount;
  error: TSMError;
}> = ({ account, error }) => (
  <AccountCard className="error-state">
    <AccountAvatar src={account.avatarUrl} disabled />
    <AccountInfo>
      <AccountName className="disabled">@{account.username}</AccountName>
      <ErrorIndicator>
        <InlineErrorComponent error={error} compact showActions />
      </ErrorIndicator>
    </AccountInfo>
    <QuickActions>
      <ActionButton onClick={() => troubleshootAccount(account.id)}>
        🔧 Fix
      </ActionButton>
    </QuickActions>
  </AccountCard>
);
```

### 2.2 Mobile Error Display (Android)

#### Material 3 Error Components
```kotlin
@Composable
fun ErrorStateCard(
    error: TSMError,
    onRetry: (() -> Unit)? = null,
    onDismiss: (() -> Unit)? = null,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(
            containerColor = getErrorContainerColor(error.severity)
        ),
        elevation = CardDefaults.cardElevation(defaultElevation = 4.dp)
    ) {
        Column(
            modifier = Modifier.padding(16.dp)
        ) {
            // Error header
            Row(
                verticalAlignment = Alignment.CenterVertically
            ) {
                Icon(
                    imageVector = getErrorIcon(error.category),
                    contentDescription = null,
                    tint = getErrorContentColor(error.severity),
                    modifier = Modifier.size(24.dp)
                )

                Spacer(modifier = Modifier.width(12.dp))

                Text(
                    text = error.title,
                    style = MaterialTheme.typography.titleMedium,
                    color = getErrorContentColor(error.severity),
                    modifier = Modifier.weight(1f)
                )

                if (onDismiss != null) {
                    IconButton(
                        onClick = onDismiss,
                        modifier = Modifier.size(24.dp)
                    ) {
                        Icon(
                            imageVector = Icons.Default.Close,
                            contentDescription = "Dismiss",
                            tint = getErrorContentColor(error.severity)
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(8.dp))

            // Error message
            Text(
                text = error.message,
                style = MaterialTheme.typography.bodyMedium,
                color = getErrorContentColor(error.severity).copy(alpha = 0.8f)
            )

            // Actions
            if (onRetry != null || error.userActions.isNotEmpty()) {
                Spacer(modifier = Modifier.height(16.dp))

                Row(
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    // Retry button
                    if (onRetry != null && error.isRecoverable) {
                        OutlinedButton(
                            onClick = onRetry,
                            colors = ButtonDefaults.outlinedButtonColors(
                                contentColor = getErrorContentColor(error.severity)
                            )
                        ) {
                            Icon(
                                imageVector = Icons.Default.Refresh,
                                contentDescription = null,
                                modifier = Modifier.size(18.dp)
                            )
                            Spacer(modifier = Modifier.width(4.dp))
                            Text("Retry")
                        }
                    }

                    // Custom user actions
                    error.userActions.forEach { action ->
                        Button(
                            onClick = { executeUserAction(action) },
                            colors = ButtonDefaults.buttonColors(
                                containerColor = getErrorContentColor(error.severity),
                                contentColor = getErrorContainerColor(error.severity)
                            )
                        ) {
                            Text(action.label)
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun ErrorSnackbar(
    error: TSMError,
    onAction: (() -> Unit)? = null,
    onDismiss: () -> Unit
) {
    val snackbarHostState = remember { SnackbarHostState() }

    LaunchedEffect(error) {
        val result = snackbarHostState.showSnackbar(
            message = error.message,
            actionLabel = if (onAction != null && error.isRecoverable) "Retry" else null,
            duration = when (error.severity) {
                ErrorSeverity.LOW -> SnackbarDuration.Short
                ErrorSeverity.MEDIUM -> SnackbarDuration.Long
                ErrorSeverity.HIGH, ErrorSeverity.CRITICAL -> SnackbarDuration.Indefinite
            }
        )

        when (result) {
            SnackbarResult.ActionPerformed -> onAction?.invoke()
            SnackbarResult.Dismissed -> onDismiss()
        }
    }

    SnackbarHost(
        hostState = snackbarHostState
    ) { snackbarData ->
        Snackbar(
            snackbarData = snackbarData,
            containerColor = getErrorContainerColor(error.severity),
            contentColor = getErrorContentColor(error.severity),
            actionColor = getErrorContentColor(error.severity)
        )
    }
}

// Account-specific error states
@Composable
fun AccountErrorListItem(
    account: TelegramAccount,
    error: TSMError,
    onRetry: () -> Unit,
    onTroubleshoot: () -> Unit
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 4.dp),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.errorContainer.copy(alpha = 0.1f)
        )
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            // Account avatar (dimmed)
            AsyncImage(
                model = account.avatarUrl,
                contentDescription = "Avatar",
                modifier = Modifier
                    .size(40.dp)
                    .clip(CircleShape)
                    .alpha(0.5f),
                placeholder = painterResource(R.drawable.ic_account_placeholder),
                colorFilter = ColorFilter.colorMatrix(
                    ColorMatrix().apply { setToSaturation(0f) }
                )
            )

            Spacer(modifier = Modifier.width(12.dp))

            // Account info with error
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = "@${account.username}",
                    style = MaterialTheme.typography.titleSmall,
                    color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.7f)
                )

                Row(
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Icon(
                        imageVector = getErrorIcon(error.category),
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.error,
                        modifier = Modifier.size(16.dp)
                    )

                    Spacer(modifier = Modifier.width(4.dp))

                    Text(
                        text = error.title,
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.error
                    )
                }
            }

            // Action buttons
            Row {
                if (error.isRecoverable) {
                    IconButton(
                        onClick = onRetry,
                        modifier = Modifier.size(36.dp)
                    ) {
                        Icon(
                            imageVector = Icons.Default.Refresh,
                            contentDescription = "Retry",
                            tint = MaterialTheme.colorScheme.primary
                        )
                    }
                }

                IconButton(
                    onClick = onTroubleshoot,
                    modifier = Modifier.size(36.dp)
                ) {
                    Icon(
                        imageVector = Icons.Default.Build,
                        contentDescription = "Troubleshoot",
                        tint = MaterialTheme.colorScheme.secondary
                    )
                }
            }
        }
    }
}

// Error severity colors
@Composable
private fun getErrorContainerColor(severity: ErrorSeverity): Color {
    return when (severity) {
        ErrorSeverity.LOW -> MaterialTheme.colorScheme.primaryContainer
        ErrorSeverity.MEDIUM -> Color(0xFFFFF3E0) // Orange container
        ErrorSeverity.HIGH -> MaterialTheme.colorScheme.errorContainer
        ErrorSeverity.CRITICAL -> Color(0xFFFFEBEE) // Deep red container
    }
}

@Composable
private fun getErrorContentColor(severity: ErrorSeverity): Color {
    return when (severity) {
        ErrorSeverity.LOW -> MaterialTheme.colorScheme.onPrimaryContainer
        ErrorSeverity.MEDIUM -> Color(0xFFE65100) // Orange content
        ErrorSeverity.HIGH -> MaterialTheme.colorScheme.onErrorContainer
        ErrorSeverity.CRITICAL -> Color(0xFFB71C1C) // Deep red content
    }
}

private fun getErrorIcon(category: ErrorCategory): ImageVector {
    return when (category) {
        ErrorCategory.NETWORK -> Icons.Default.CloudOff
        ErrorCategory.AUTHENTICATION -> Icons.Default.Lock
        ErrorCategory.CORRUPTION -> Icons.Default.Warning
        ErrorCategory.STORAGE_FULL -> Icons.Default.Storage
        ErrorCategory.TELEGRAM_API -> Icons.Default.Api
        ErrorCategory.SESSION_INVALID -> Icons.Default.Key
        else -> Icons.Default.Error
    }
}
```

## 3. Progressive Error Disclosure

### 3.1 Layered Information Architecture

#### Error Information Levels
```typescript
interface ErrorInformationLevel {
  level: 'basic' | 'detailed' | 'technical' | 'diagnostic';
  targetAudience: 'general' | 'power_user' | 'developer' | 'support';
  content: ErrorContent;
}

interface ErrorContent {
  title: string;
  message: string;
  explanation?: string;
  recommendations?: string[];
  technicalDetails?: string;
  diagnosticData?: DiagnosticData;
}

const ErrorDisclosureComponent: React.FC<{
  error: TSMError;
  initialLevel?: string;
}> = ({ error, initialLevel = 'basic' }) => {
  const [currentLevel, setCurrentLevel] = useState(initialLevel);
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set());

  const levels: ErrorInformationLevel[] = [
    {
      level: 'basic',
      targetAudience: 'general',
      content: {
        title: error.title,
        message: error.message,
        recommendations: getUserFriendlyRecommendations(error)
      }
    },
    {
      level: 'detailed',
      targetAudience: 'power_user',
      content: {
        title: error.title,
        message: error.message,
        explanation: getDetailedExplanation(error),
        recommendations: getAdvancedRecommendations(error)
      }
    },
    {
      level: 'technical',
      targetAudience: 'developer',
      content: {
        title: error.title,
        message: error.message,
        explanation: getTechnicalExplanation(error),
        technicalDetails: error.technicalDetails,
        recommendations: getTechnicalRecommendations(error)
      }
    },
    {
      level: 'diagnostic',
      targetAudience: 'support',
      content: {
        title: error.title,
        message: error.message,
        diagnosticData: collectDiagnosticData(error)
      }
    }
  ];

  const currentLevelData = levels.find(l => l.level === currentLevel) || levels[0];

  return (
    <ErrorDisclosureContainer>
      {/* Level selector */}
      <LevelSelector>
        {levels.map(level => (
          <LevelButton
            key={level.level}
            active={currentLevel === level.level}
            onClick={() => setCurrentLevel(level.level)}
          >
            {formatLevelName(level.level)}
          </LevelButton>
        ))}
      </LevelSelector>

      {/* Content display */}
      <ErrorContentDisplay>
        <ContentTitle>{currentLevelData.content.title}</ContentTitle>
        <ContentMessage>{currentLevelData.content.message}</ContentMessage>

        {currentLevelData.content.explanation && (
          <ExpandableSection
            title="Why this happened"
            isExpanded={expandedSections.has('explanation')}
            onToggle={() => toggleSection('explanation')}
          >
            {currentLevelData.content.explanation}
          </ExpandableSection>
        )}

        {currentLevelData.content.recommendations && (
          <ExpandableSection
            title="What you can do"
            isExpanded={expandedSections.has('recommendations')}
            onToggle={() => toggleSection('recommendations')}
          >
            <RecommendationsList>
              {currentLevelData.content.recommendations.map((rec, index) => (
                <RecommendationItem key={index}>
                  {rec}
                </RecommendationItem>
              ))}
            </RecommendationsList>
          </ExpandableSection>
        )}

        {currentLevelData.content.technicalDetails && (
          <ExpandableSection
            title="Technical details"
            isExpanded={expandedSections.has('technical')}
            onToggle={() => toggleSection('technical')}
          >
            <TechnicalDetailsDisplay>
              <pre>{currentLevelData.content.technicalDetails}</pre>
            </TechnicalDetailsDisplay>
          </ExpandableSection>
        )}

        {currentLevelData.content.diagnosticData && (
          <ExpandableSection
            title="Diagnostic information"
            isExpanded={expandedSections.has('diagnostic')}
            onToggle={() => toggleSection('diagnostic')}
          >
            <DiagnosticDataDisplay data={currentLevelData.content.diagnosticData} />
          </ExpandableSection>
        )}
      </ErrorContentDisplay>
    </ErrorDisclosureContainer>
  );

  function toggleSection(section: string) {
    const newExpanded = new Set(expandedSections);
    if (newExpanded.has(section)) {
      newExpanded.delete(section);
    } else {
      newExpanded.add(section);
    }
    setExpandedSections(newExpanded);
  }
};
```

### 3.2 Context-Aware Error Messages

#### Smart Error Message Generation
```typescript
class ContextAwareErrorMessages {
  private userExperience: UserExperience;
  private accountContext: AccountContext;
  private systemContext: SystemContext;

  generateErrorMessage(error: TSMError): ErrorContent {
    const baseMessage = this.getBaseMessage(error);
    const contextualizations = this.applyContextualizations(error, baseMessage);

    return {
      ...baseMessage,
      ...contextualizations,
      recommendations: this.generateContextualRecommendations(error)
    };
  }

  private applyContextualizations(error: TSMError, baseMessage: ErrorContent): Partial<ErrorContent> {
    const contextualizations: Partial<ErrorContent> = {};

    // User experience level contextualization
    if (this.userExperience.level === 'beginner') {
      contextualizations.message = this.simplifyLanguage(baseMessage.message);
      contextualizations.explanation = this.addBeginnerExplanation(error);
    } else if (this.userExperience.level === 'advanced') {
      contextualizations.message = this.addTechnicalContext(baseMessage.message);
    }

    // Account-specific contextualization
    if (error.context.accountId) {
      const account = this.getAccount(error.context.accountId);

      if (account.isBusinessAccount) {
        contextualizations.title = `Business Account Error: ${baseMessage.title}`;
        contextualizations.recommendations = this.addBusinessAccountRecommendations(error);
      }

      if (account.securityLevel === 'high') {
        contextualizations.explanation = this.addSecurityContext(baseMessage.explanation);
      }
    }

    // Time-based contextualization
    const currentHour = new Date().getHours();
    if (error.category === ErrorCategory.NETWORK && (currentHour < 6 || currentHour > 22)) {
      contextualizations.explanation += ' Network issues may be related to off-peak maintenance.';
    }

    // Frequency-based contextualization
    const recentSimilarErrors = this.getRecentSimilarErrors(error, 24 * 60 * 60 * 1000); // 24 hours
    if (recentSimilarErrors.length > 3) {
      contextualizations.message = `Recurring issue: ${baseMessage.message}`;
      contextualizations.recommendations = [
        'This issue has occurred multiple times recently. Consider reaching out to support.',
        ...baseMessage.recommendations || []
      ];
    }

    return contextualizations;
  }

  private generateContextualRecommendations(error: TSMError): string[] {
    const recommendations: string[] = [];

    // Base recommendations by error category
    const baseRecs = this.getBaseRecommendations(error.category);
    recommendations.push(...baseRecs);

    // Context-specific recommendations
    if (error.context.accountId) {
      const account = this.getAccount(error.context.accountId);

      // Account type specific
      if (account.accountType === 'business') {
        recommendations.push('Consider checking with your IT administrator');
        recommendations.push('Business accounts may have additional security requirements');
      }

      // Security level specific
      if (account.securityLevel === 'yubikey') {
        recommendations.push('Ensure your YubiKey is properly connected');
        recommendations.push('Try touching the YubiKey when prompted');
      }

      // Usage pattern specific
      if (account.isHighUsage) {
        recommendations.push('High-usage accounts may hit rate limits more frequently');
        recommendations.push('Consider spreading operations across multiple time periods');
      }
    }

    // Platform-specific recommendations
    if (this.systemContext.platform === 'mobile') {
      recommendations.push('Ensure you have sufficient battery and storage space');
      recommendations.push('Try switching between WiFi and mobile data');
    } else {
      recommendations.push('Check your desktop firewall and antivirus settings');
      recommendations.push('Verify system date and time are correct');
    }

    // Time-sensitive recommendations
    const now = new Date();
    if (error.category === ErrorCategory.NETWORK) {
      if (now.getHours() >= 17 && now.getHours() <= 19) {
        recommendations.push('Peak hours may cause slower connections');
      }
    }

    return this.deduplicateAndPrioritizeRecommendations(recommendations);
  }
}

// Example usage
const errorMessageGenerator = new ContextAwareErrorMessages();

// For a beginner user with a business account
const beginnerBusinessError = errorMessageGenerator.generateErrorMessage({
  category: ErrorCategory.AUTHENTICATION,
  context: {
    accountId: 'business_account_123',
    userExperienceLevel: 'beginner'
  }
});
// Result: Simplified language, business context, step-by-step guidance

// For an advanced user with personal account
const advancedPersonalError = errorMessageGenerator.generateErrorMessage({
  category: ErrorCategory.NETWORK,
  context: {
    accountId: 'personal_account_456',
    userExperienceLevel: 'advanced'
  }
});
// Result: Technical details, advanced troubleshooting options
```

## 4. Proactive Error Prevention

### 4.1 Health Monitoring and Early Warning

#### System Health Dashboard
```typescript
interface SystemHealthMetrics {
  network: NetworkHealth;
  storage: StorageHealth;
  memory: MemoryHealth;
  accounts: AccountHealth[];
  services: ServiceHealth[];
  predictions: HealthPrediction[];
}

interface HealthPrediction {
  issue: string;
  probability: number;
  timeToImpact: number; // milliseconds
  severity: ErrorSeverity;
  preventionActions: PreventionAction[];
}

class ProactiveHealthMonitor {
  private healthMetrics: SystemHealthMetrics;
  private predictionModel: HealthPredictionModel;
  private alertThresholds: AlertThresholds;

  async monitorSystemHealth(): Promise<void> {
    // Continuous monitoring loop
    setInterval(async () => {
      const metrics = await this.collectHealthMetrics();
      const predictions = await this.generatePredictions(metrics);

      // Check for concerning trends
      const concerningPredictions = predictions.filter(
        p => p.probability > 0.7 && p.severity >= ErrorSeverity.MEDIUM
      );

      if (concerningPredictions.length > 0) {
        await this.handleHealthConcerns(concerningPredictions);
      }

      this.updateHealthDashboard(metrics, predictions);
    }, 30000); // Every 30 seconds
  }

  private async generatePredictions(metrics: SystemHealthMetrics): Promise<HealthPrediction[]> {
    const predictions: HealthPrediction[] = [];

    // Network degradation prediction
    if (metrics.network.latency > 500 && metrics.network.trend === 'increasing') {
      predictions.push({
        issue: 'Network connection may fail soon',
        probability: 0.8,
        timeToImpact: 300000, // 5 minutes
        severity: ErrorSeverity.HIGH,
        preventionActions: [
          { type: 'enable_offline_mode', priority: 1 },
          { type: 'cache_critical_data', priority: 2 },
          { type: 'notify_user', priority: 3 }
        ]
      });
    }

    // Storage space prediction
    const storageUsageRate = this.calculateStorageUsageRate(metrics.storage);
    if (storageUsageRate > 0 && metrics.storage.available < 1024 * 1024 * 100) { // 100MB
      const timeToFull = metrics.storage.available / storageUsageRate;
      predictions.push({
        issue: 'Storage space will be exhausted',
        probability: 0.9,
        timeToImpact: timeToFull,
        severity: ErrorSeverity.HIGH,
        preventionActions: [
          { type: 'cleanup_cache', priority: 1 },
          { type: 'archive_old_data', priority: 2 },
          { type: 'warn_user', priority: 3 }
        ]
      });
    }

    // Account session expiration prediction
    metrics.accounts.forEach(account => {
      if (account.sessionExpiresAt) {
        const timeToExpiration = account.sessionExpiresAt.getTime() - Date.now();
        if (timeToExpiration < 3600000) { // 1 hour
          predictions.push({
            issue: `Session for @${account.username} will expire soon`,
            probability: 1.0,
            timeToImpact: timeToExpiration,
            severity: ErrorSeverity.MEDIUM,
            preventionActions: [
              { type: 'refresh_session', priority: 1, accountId: account.id },
              { type: 'notify_user', priority: 2, accountId: account.id }
            ]
          });
        }
      }
    });

    return predictions;
  }

  private async handleHealthConcerns(predictions: HealthPrediction[]): Promise<void> {
    for (const prediction of predictions) {
      // Execute high-priority prevention actions automatically
      const automaticActions = prediction.preventionActions.filter(
        action => action.priority <= 2 && action.type !== 'notify_user'
      );

      for (const action of automaticActions) {
        try {
          await this.executePreventionAction(action);
        } catch (error) {
          console.warn(`Failed to execute prevention action ${action.type}:`, error);
        }
      }

      // Show user notification for significant concerns
      if (prediction.severity >= ErrorSeverity.HIGH) {
        this.showProactiveWarning(prediction);
      }
    }
  }

  private showProactiveWarning(prediction: HealthPrediction): void {
    const notification: ProactiveNotification = {
      type: 'health_warning',
      title: 'Potential Issue Detected',
      message: `${prediction.issue} (${Math.round(prediction.probability * 100)}% chance)`,
      severity: prediction.severity,
      timeToImpact: prediction.timeToImpact,
      preventionActions: prediction.preventionActions.filter(
        action => action.type === 'notify_user' || action.priority === 3
      ),
      dismissible: true,
      autoHideAfter: 30000 // 30 seconds
    };

    this.notificationService.show(notification);
  }
}
```

#### Predictive Error Prevention UI
```typescript
const HealthWarningCard: React.FC<{
  prediction: HealthPrediction;
  onPreventionAction: (action: PreventionAction) => void;
  onDismiss: () => void;
}> = ({ prediction, onPreventionAction, onDismiss }) => {
  const timeToImpact = formatTimeToImpact(prediction.timeToImpact);
  const probabilityPercentage = Math.round(prediction.probability * 100);

  return (
    <WarningCard severity={prediction.severity}>
      <WarningHeader>
        <WarningIcon severity={prediction.severity}>⚠️</WarningIcon>
        <WarningTitle>Potential Issue Detected</WarningTitle>
        <DismissButton onClick={onDismiss}>✕</DismissButton>
      </WarningHeader>

      <WarningContent>
        <IssuePrediction>
          <IssueText>{prediction.issue}</IssueText>
          <ProbabilityBadge probability={prediction.probability}>
            {probabilityPercentage}% likely
          </ProbabilityBadge>
        </IssuePrediction>

        <TimeToImpact>
          <Clock>🕒</Clock>
          <TimeText>Expected in {timeToImpact}</TimeText>
        </TimeToImpact>

        {prediction.preventionActions.length > 0 && (
          <PreventionActions>
            <ActionsTitle>Recommended actions:</ActionsTitle>
            {prediction.preventionActions.map((action, index) => (
              <PreventionActionButton
                key={index}
                action={action}
                onClick={() => onPreventionAction(action)}
              >
                {getActionIcon(action.type)} {getActionLabel(action.type)}
              </PreventionActionButton>
            ))}
          </PreventionActions>
        )}
      </WarningContent>
    </WarningCard>
  );
};

const SystemHealthDashboard: React.FC = () => {
  const { healthMetrics, predictions } = useSystemHealth();

  return (
    <HealthDashboard>
      <DashboardHeader>
        <Title>System Health</Title>
        <OverallHealthIndicator health={healthMetrics.overall} />
      </DashboardHeader>

      {/* Health warnings */}
      {predictions.filter(p => p.severity >= ErrorSeverity.MEDIUM).map((prediction, index) => (
        <HealthWarningCard
          key={index}
          prediction={prediction}
          onPreventionAction={executePreventionAction}
          onDismiss={() => dismissPrediction(prediction)}
        />
      ))}

      {/* Health metrics grid */}
      <MetricsGrid>
        <MetricCard>
          <MetricTitle>Network</MetricTitle>
          <MetricValue status={healthMetrics.network.status}>
            {healthMetrics.network.latency}ms
          </MetricValue>
          <MetricTrend trend={healthMetrics.network.trend} />
        </MetricCard>

        <MetricCard>
          <MetricTitle>Storage</MetricTitle>
          <MetricValue status={healthMetrics.storage.status}>
            {formatBytes(healthMetrics.storage.available)} free
          </MetricValue>
          <ProgressBar
            value={healthMetrics.storage.usedPercentage}
            max={100}
            status={getStorageStatus(healthMetrics.storage.usedPercentage)}
          />
        </MetricCard>

        <MetricCard>
          <MetricTitle>Memory</MetricTitle>
          <MetricValue status={healthMetrics.memory.status}>
            {healthMetrics.memory.usedPercentage}% used
          </MetricValue>
          <ProgressBar
            value={healthMetrics.memory.usedPercentage}
            max={100}
            status={getMemoryStatus(healthMetrics.memory.usedPercentage)}
          />
        </MetricCard>

        <MetricCard>
          <MetricTitle>Active Accounts</MetricTitle>
          <MetricValue status="healthy">
            {healthMetrics.accounts.filter(a => a.status === 'active').length}
          </MetricValue>
          <SubText>
            {healthMetrics.accounts.filter(a => a.hasIssues).length} with issues
          </SubText>
        </MetricCard>
      </MetricsGrid>

      {/* Recent health events */}
      <RecentEvents>
        <SectionTitle>Recent Events</SectionTitle>
        <EventsList>
          {healthMetrics.recentEvents.map((event, index) => (
            <EventItem key={index} severity={event.severity}>
              <EventIcon>{getEventIcon(event.type)}</EventIcon>
              <EventContent>
                <EventTitle>{event.title}</EventTitle>
                <EventTime>{formatRelativeTime(event.timestamp)}</EventTime>
              </EventContent>
            </EventItem>
          ))}
        </EventsList>
      </RecentEvents>
    </HealthDashboard>
  );
};
```

## 5. Error Analytics and Learning

### 5.1 Error Pattern Recognition

#### Machine Learning Error Analysis
```typescript
class ErrorAnalyticsEngine {
  private errorDatabase: ErrorDatabase;
  private patternRecognizer: PatternRecognizer;
  private insightGenerator: InsightGenerator;

  async analyzeErrorPatterns(): Promise<ErrorInsights> {
    const recentErrors = await this.errorDatabase.getRecentErrors(30); // 30 days

    // Pattern recognition
    const patterns = await this.patternRecognizer.identifyPatterns(recentErrors);

    // Generate insights
    const insights = await this.insightGenerator.generateInsights(patterns);

    return {
      patterns,
      insights,
      recommendations: this.generateRecommendations(patterns, insights),
      metrics: this.calculateMetrics(recentErrors)
    };
  }

  private async identifyErrorClusters(errors: TSMError[]): Promise<ErrorCluster[]> {
    // Group errors by similarity
    const clusters: ErrorCluster[] = [];

    // Time-based clustering
    const timeClusters = this.clusterByTime(errors, 3600000); // 1 hour windows

    // Contextual clustering
    const contextClusters = this.clusterByContext(errors);

    // Severity clustering
    const severityClusters = this.clusterBySeverity(errors);

    return [...timeClusters, ...contextClusters, ...severityClusters];
  }

  private generateRecommendations(
    patterns: ErrorPattern[],
    insights: ErrorInsight[]
  ): Recommendation[] {
    const recommendations: Recommendation[] = [];

    // Pattern-based recommendations
    patterns.forEach(pattern => {
      if (pattern.frequency > 5 && pattern.confidence > 0.8) {
        recommendations.push({
          type: 'pattern_prevention',
          priority: 'high',
          title: `Prevent recurring ${pattern.errorCategory} errors`,
          description: `This error pattern occurs ${pattern.frequency} times on average. ${pattern.suggestedPrevention}`,
          actions: pattern.preventionActions
        });
      }
    });

    // Insight-based recommendations
    insights.forEach(insight => {
      if (insight.actionable && insight.impact === 'high') {
        recommendations.push({
          type: 'insight_action',
          priority: insight.urgency,
          title: insight.title,
          description: insight.description,
          actions: insight.suggestedActions
        });
      }
    });

    return recommendations.sort((a, b) => this.getPriorityWeight(b.priority) - this.getPriorityWeight(a.priority));
  }
}

interface ErrorPattern {
  id: string;
  errorCategory: ErrorCategory;
  frequency: number;
  confidence: number;
  triggerConditions: TriggerCondition[];
  suggestedPrevention: string;
  preventionActions: PreventionAction[];
}

interface ErrorInsight {
  id: string;
  title: string;
  description: string;
  type: 'trend' | 'correlation' | 'anomaly' | 'prediction';
  confidence: number;
  impact: 'low' | 'medium' | 'high';
  urgency: 'low' | 'medium' | 'high';
  actionable: boolean;
  suggestedActions: InsightAction[];
}

// Usage in dashboard
const ErrorAnalyticsDashboard: React.FC = () => {
  const { analytics, isLoading } = useErrorAnalytics();

  if (isLoading) {
    return <LoadingSpinner />;
  }

  return (
    <AnalyticsDashboard>
      <DashboardHeader>
        <Title>Error Analytics</Title>
        <TimeRangeSelector />
      </DashboardHeader>

      {/* Key metrics */}
      <MetricsOverview>
        <MetricCard>
          <MetricTitle>Error Rate</MetricTitle>
          <MetricValue>{analytics.metrics.errorRate.toFixed(2)}%</MetricValue>
          <MetricChange change={analytics.metrics.errorRateChange} />
        </MetricCard>

        <MetricCard>
          <MetricTitle>MTTR</MetricTitle>
          <MetricValue>{formatDuration(analytics.metrics.meanTimeToResolution)}</MetricValue>
          <MetricChange change={analytics.metrics.mttrChange} />
        </MetricCard>

        <MetricCard>
          <MetricTitle>Success Rate</MetricTitle>
          <MetricValue>{analytics.metrics.recoverySuccessRate.toFixed(1)}%</MetricValue>
          <MetricChange change={analytics.metrics.recoveryRateChange} />
        </MetricCard>
      </MetricsOverview>

      {/* Error patterns */}
      <PatternsSection>
        <SectionTitle>Identified Patterns</SectionTitle>
        {analytics.patterns.map(pattern => (
          <PatternCard key={pattern.id}>
            <PatternHeader>
              <PatternTitle>{pattern.errorCategory} Pattern</PatternTitle>
              <ConfidenceBadge confidence={pattern.confidence}>
                {Math.round(pattern.confidence * 100)}% confidence
              </ConfidenceBadge>
            </PatternHeader>
            <PatternDescription>
              Occurs {pattern.frequency} times on average when {pattern.triggerConditions.map(c => c.description).join(' and ')}
            </PatternDescription>
            <PatternActions>
              {pattern.preventionActions.map((action, index) => (
                <ActionButton key={index} onClick={() => executePreventionAction(action)}>
                  {getActionLabel(action.type)}
                </ActionButton>
              ))}
            </PatternActions>
          </PatternCard>
        ))}
      </PatternsSection>

      {/* Insights */}
      <InsightsSection>
        <SectionTitle>Key Insights</SectionTitle>
        {analytics.insights.map(insight => (
          <InsightCard key={insight.id} impact={insight.impact}>
            <InsightHeader>
              <InsightTitle>{insight.title}</InsightTitle>
              <ImpactBadge impact={insight.impact}>{insight.impact} impact</ImpactBadge>
            </InsightHeader>
            <InsightDescription>{insight.description}</InsightDescription>
            {insight.actionable && (
              <InsightActions>
                {insight.suggestedActions.map((action, index) => (
                  <ActionButton key={index} onClick={() => executeInsightAction(action)}>
                    {action.label}
                  </ActionButton>
                ))}
              </InsightActions>
            )}
          </InsightCard>
        ))}
      </InsightsSection>

      {/* Recommendations */}
      <RecommendationsSection>
        <SectionTitle>Recommendations</SectionTitle>
        {analytics.recommendations.map(recommendation => (
          <RecommendationCard key={recommendation.id} priority={recommendation.priority}>
            <RecommendationTitle>{recommendation.title}</RecommendationTitle>
            <RecommendationDescription>{recommendation.description}</RecommendationDescription>
            <RecommendationActions>
              {recommendation.actions.map((action, index) => (
                <ActionButton key={index} onClick={() => executeRecommendationAction(action)}>
                  {action.label}
                </ActionButton>
              ))}
            </RecommendationActions>
          </RecommendationCard>
        ))}
      </RecommendationsSection>
    </AnalyticsDashboard>
  );
};
```

## 6. Cross-Platform Consistency

### 6.1 Unified Error Experience

#### Shared Error Standards
```typescript
// Shared error display standards across platforms
interface ErrorDisplayStandards {
  severityColors: Record<ErrorSeverity, string>;
  iconMapping: Record<ErrorCategory, string>;
  animationDurations: {
    fadeIn: number;
    fadeOut: number;
    slideIn: number;
    slideOut: number;
  };
  spacing: {
    small: number;
    medium: number;
    large: number;
  };
  typography: {
    title: TypographyStyle;
    message: TypographyStyle;
    action: TypographyStyle;
  };
}

const ERROR_DISPLAY_STANDARDS: ErrorDisplayStandards = {
  severityColors: {
    [ErrorSeverity.LOW]: '#2196F3',
    [ErrorSeverity.MEDIUM]: '#FF9800',
    [ErrorSeverity.HIGH]: '#F44336',
    [ErrorSeverity.CRITICAL]: '#D32F2F'
  },
  iconMapping: {
    [ErrorCategory.NETWORK]: '🌐',
    [ErrorCategory.AUTHENTICATION]: '🔐',
    [ErrorCategory.CORRUPTION]: '⚠️',
    [ErrorCategory.STORAGE_FULL]: '💾',
    [ErrorCategory.TELEGRAM_API]: '📱',
    [ErrorCategory.SESSION_INVALID]: '🔑'
  },
  animationDurations: {
    fadeIn: 300,
    fadeOut: 200,
    slideIn: 250,
    slideOut: 200
  },
  spacing: {
    small: 8,
    medium: 16,
    large: 24
  },
  typography: {
    title: { size: 18, weight: 'medium' },
    message: { size: 14, weight: 'normal' },
    action: { size: 14, weight: 'medium' }
  }
};

// Cross-platform error message formatting
class UnifiedErrorFormatter {
  static formatForPlatform(error: TSMError, platform: 'desktop' | 'mobile'): FormattedError {
    const baseFormat = this.getBaseFormat(error);

    if (platform === 'mobile') {
      return {
        ...baseFormat,
        title: this.truncateForMobile(baseFormat.title, 40),
        message: this.truncateForMobile(baseFormat.message, 120),
        actions: baseFormat.actions.slice(0, 2) // Limit actions on mobile
      };
    }

    return baseFormat;
  }

  static getConsistentStyling(error: TSMError, platform: 'desktop' | 'mobile') {
    return {
      backgroundColor: ERROR_DISPLAY_STANDARDS.severityColors[error.severity] + '20',
      borderColor: ERROR_DISPLAY_STANDARDS.severityColors[error.severity],
      icon: ERROR_DISPLAY_STANDARDS.iconMapping[error.category],
      animation: platform === 'mobile' ? 'slideIn' : 'fadeIn'
    };
  }
}
```

## 7. Testing and Validation

### 7.1 Error Scenario Testing

#### Comprehensive Error Testing Framework
```typescript
interface ErrorTestScenario {
  id: string;
  name: string;
  description: string;
  errorType: ErrorCategory;
  severity: ErrorSeverity;
  setup: () => Promise<void>;
  trigger: () => Promise<TSMError>;
  expectedBehavior: ErrorExpectation;
  cleanup: () => Promise<void>;
}

interface ErrorExpectation {
  shouldShowDialog: boolean;
  shouldShowSnackbar: boolean;
  shouldAttemptRecovery: boolean;
  shouldLogError: boolean;
  shouldNotifyUser: boolean;
  recoveryTimeLimit: number; // milliseconds
  userActionRequired: boolean;
}

const ERROR_TEST_SCENARIOS: ErrorTestScenario[] = [
  {
    id: 'network_timeout',
    name: 'Network Timeout',
    description: 'Test network timeout handling during account switch',
    errorType: ErrorCategory.NETWORK,
    severity: ErrorSeverity.MEDIUM,
    setup: async () => {
      await mockNetworkDelay(10000); // 10 second delay
    },
    trigger: async () => {
      return await attemptAccountSwitch('test_account');
    },
    expectedBehavior: {
      shouldShowDialog: false,
      shouldShowSnackbar: true,
      shouldAttemptRecovery: true,
      shouldLogError: true,
      shouldNotifyUser: true,
      recoveryTimeLimit: 30000,
      userActionRequired: false
    },
    cleanup: async () => {
      await resetNetworkMock();
    }
  },

  {
    id: 'session_corruption',
    name: 'Session File Corruption',
    description: 'Test handling of corrupted session files',
    errorType: ErrorCategory.CORRUPTION,
    severity: ErrorSeverity.HIGH,
    setup: async () => {
      await corruptSessionFile('test_account');
    },
    trigger: async () => {
      return await loadSession('test_account');
    },
    expectedBehavior: {
      shouldShowDialog: true,
      shouldShowSnackbar: false,
      shouldAttemptRecovery: true,
      shouldLogError: true,
      shouldNotifyUser: true,
      recoveryTimeLimit: 60000,
      userActionRequired: true
    },
    cleanup: async () => {
      await restoreSessionFile('test_account');
    }
  },

  {
    id: 'yubikey_disconnected',
    name: 'YubiKey Disconnected',
    description: 'Test YubiKey disconnection during authentication',
    errorType: ErrorCategory.YUBIKEY,
    severity: ErrorSeverity.HIGH,
    setup: async () => {
      await mockYubiKeyDisconnection();
    },
    trigger: async () => {
      return await authenticateWithYubiKey();
    },
    expectedBehavior: {
      shouldShowDialog: true,
      shouldShowSnackbar: false,
      shouldAttemptRecovery: false,
      shouldLogError: true,
      shouldNotifyUser: true,
      recoveryTimeLimit: 0,
      userActionRequired: true
    },
    cleanup: async () => {
      await restoreYubiKeyMock();
    }
  }
];

class ErrorHandlingTestRunner {
  async runAllScenarios(): Promise<TestResults> {
    const results: TestResult[] = [];

    for (const scenario of ERROR_TEST_SCENARIOS) {
      try {
        const result = await this.runScenario(scenario);
        results.push(result);
      } catch (error) {
        results.push({
          scenarioId: scenario.id,
          passed: false,
          error: error.message,
          duration: 0
        });
      }
    }

    return {
      totalScenarios: ERROR_TEST_SCENARIOS.length,
      passedScenarios: results.filter(r => r.passed).length,
      failedScenarios: results.filter(r => !r.passed).length,
      results
    };
  }

  private async runScenario(scenario: ErrorTestScenario): Promise<TestResult> {
    const startTime = Date.now();

    try {
      // Setup
      await scenario.setup();

      // Trigger error
      const error = await scenario.trigger();

      // Validate behavior
      const validationResults = await this.validateErrorBehavior(error, scenario.expectedBehavior);

      // Cleanup
      await scenario.cleanup();

      return {
        scenarioId: scenario.id,
        passed: validationResults.allPassed,
        validationResults,
        duration: Date.now() - startTime
      };

    } catch (error) {
      await scenario.cleanup();
      throw error;
    }
  }

  private async validateErrorBehavior(
    error: TSMError,
    expected: ErrorExpectation
  ): Promise<ValidationResults> {
    const checks: ValidationCheck[] = [];

    // Check dialog display
    checks.push({
      name: 'Dialog display',
      expected: expected.shouldShowDialog,
      actual: this.isDialogVisible(),
      passed: expected.shouldShowDialog === this.isDialogVisible()
    });

    // Check snackbar display
    checks.push({
      name: 'Snackbar display',
      expected: expected.shouldShowSnackbar,
      actual: this.isSnackbarVisible(),
      passed: expected.shouldShowSnackbar === this.isSnackbarVisible()
    });

    // Check recovery attempt
    if (expected.shouldAttemptRecovery) {
      const recoveryAttempted = await this.waitForRecoveryAttempt(expected.recoveryTimeLimit);
      checks.push({
        name: 'Recovery attempt',
        expected: true,
        actual: recoveryAttempted,
        passed: recoveryAttempted
      });
    }

    // Check error logging
    checks.push({
      name: 'Error logging',
      expected: expected.shouldLogError,
      actual: this.wasErrorLogged(error.id),
      passed: expected.shouldLogError === this.wasErrorLogged(error.id)
    });

    return {
      allPassed: checks.every(check => check.passed),
      checks
    };
  }
}

// Usage in test suite
describe('Error Handling System', () => {
  let testRunner: ErrorHandlingTestRunner;

  beforeEach(() => {
    testRunner = new ErrorHandlingTestRunner();
  });

  test('All error scenarios handle correctly', async () => {
    const results = await testRunner.runAllScenarios();

    expect(results.passedScenarios).toBe(results.totalScenarios);

    if (results.failedScenarios > 0) {
      console.log('Failed scenarios:', results.results.filter(r => !r.passed));
    }
  });

  test('Critical errors show appropriate UI', async () => {
    const criticalScenarios = ERROR_TEST_SCENARIOS.filter(
      s => s.severity === ErrorSeverity.CRITICAL
    );

    for (const scenario of criticalScenarios) {
      const result = await testRunner.runScenario(scenario);
      expect(result.passed).toBe(true);

      // Critical errors should always show dialog
      const dialogCheck = result.validationResults?.checks.find(c => c.name === 'Dialog display');
      expect(dialogCheck?.passed).toBe(true);
    }
  });
});
```

This comprehensive error handling and feedback system specification ensures robust, user-friendly error management across TSM's Telegram integration, providing clear communication, effective recovery mechanisms, and continuous improvement through analytics and learning.