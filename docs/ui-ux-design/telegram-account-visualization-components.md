# Telegram Account Visualization & Management UX Components

## Overview

This document defines the specific UI components and interaction patterns for visualizing and managing Telegram accounts within the TSM system. These components transform generic session data into intuitive, Telegram-branded visual elements that users can easily understand and interact with.

## 1. Account Card Components

### 1.1 Compact Account Card

#### Visual Structure
```
┌─────────────────────────────────────────────────────────────┐
│ ┌─Avatar─┐ @username                    Status Badge 🟢    │
│ │   👤   │ Display Name                                     │
│ │   64px │ +1-555-0123                  Last Seen: 2m ago  │
│ └───────┘                                                   │
│ ──────────────────────────────────────────────────────────── │
│ 🔔 5 unread    📊 Active    💼 Work    ⭐ Favorite        │
│ [Switch] [Options ⋯]                                       │
└─────────────────────────────────────────────────────────────┘
```

#### Component Props (React/TypeScript)
```typescript
interface CompactAccountCardProps {
  account: TelegramAccount;
  isActive: boolean;
  unreadCount: number;
  lastActivity: Date;
  onSwitch: (accountId: string) => void;
  onOptions: (accountId: string) => void;
  className?: string;
}

interface TelegramAccount {
  id: string;
  username: string;
  displayName: string;
  phoneNumber: string;
  avatarUrl?: string;
  status: 'online' | 'away' | 'offline';
  accountType: 'personal' | 'business' | 'bot' | 'test';
  tags: string[];
  isFavorite: boolean;
  lastSeen: Date;
  securityLevel: 'basic' | 'yubikey' | 'enterprise';
}
```

### 1.2 Expanded Account Card

#### Visual Structure
```
┌─────────────────────────────────────────────────────────────────┐
│ ┌─Avatar─┐ @businessaccount                     🟢 Online       │
│ │   👤   │ Business Account Ltd.                              │
│ │  128px │ +1-555-0123                                        │
│ │   🛡️   │ 🔐 YubiKey Protected                               │
│ └───────┘                                                      │
│ ──────────────────────────────────────────────────────────────── │
│ Account Details:                                                │
│ 📍 Location: New York, US        📅 Created: Jan 15, 2024     │
│ 💼 Type: Business                 🏷️ Tags: work, client       │
│ 🔐 2FA Enabled                    📱 Devices: 2 active        │
│ ──────────────────────────────────────────────────────────────── │
│ Activity Summary:                                               │
│ 🔔 12 unread messages from 3 chats                            │
│ 📞 Last call: 2h ago with @client_contact                     │
│ 📤 Last message: 15min ago to @team_group                     │
│ 📊 Daily usage: 4.2h average                                  │
│ ──────────────────────────────────────────────────────────────── │
│ Recent Chats:                                                   │
│ 👥 Team Standup (5 unread)       🏢 Client Project (2 unread) │
│ 👤 John Smith (3 unread)         📢 Announcements (2 unread)  │
│ ──────────────────────────────────────────────────────────────── │
│ Quick Actions:                                                  │
│ [🔄 Switch To] [📤 Export] [💾 Backup] [⚙️ Settings] [📁 Archive] │
└─────────────────────────────────────────────────────────────────┘
```

#### Component Implementation (React)
```typescript
const ExpandedAccountCard: React.FC<ExpandedAccountCardProps> = ({
  account,
  activityData,
  recentChats,
  onSwitch,
  onExport,
  onBackup,
  onSettings,
  onArchive
}) => {
  return (
    <Card className="expanded-account-card">
      <CardHeader>
        <AccountAvatar
          src={account.avatarUrl}
          size="large"
          securityLevel={account.securityLevel}
        />
        <AccountInfo account={account} />
        <StatusBadge status={account.status} lastSeen={account.lastSeen} />
      </CardHeader>

      <CardContent>
        <AccountDetails account={account} />
        <ActivitySummary data={activityData} />
        <RecentChats chats={recentChats} />
      </CardContent>

      <CardActions>
        <QuickActionButtons
          onSwitch={() => onSwitch(account.id)}
          onExport={() => onExport(account.id)}
          onBackup={() => onBackup(account.id)}
          onSettings={() => onSettings(account.id)}
          onArchive={() => onArchive(account.id)}
        />
      </CardActions>
    </Card>
  );
};
```

### 1.3 Grid View Card

#### Visual Structure (Optimized for Grid Layout)
```
┌─────────────────────────┐
│ ┌─Avatar─┐   Status 🟢  │
│ │   👤   │              │
│ │  48px  │   @username  │
│ └───────┘              │
│ Display Name           │
│ ──────────────────────  │
│ 🔔 5  📊 High  💼 Work │
│ ──────────────────────  │
│ [Switch] [⋯ More]      │
└─────────────────────────┘
```

## 2. Status Indicators

### 2.1 Connection Status Component

#### Visual States
```typescript
const StatusIndicator: React.FC<StatusIndicatorProps> = ({ status, lastSeen }) => {
  const getStatusConfig = (status: AccountStatus) => {
    switch (status) {
      case 'online':
        return { icon: '🟢', color: '#4eaa5a', text: 'Online' };
      case 'away':
        return { icon: '🟡', color: '#fab23c', text: 'Away' };
      case 'offline':
        return { icon: '🔴', color: '#e53e3e', text: 'Offline' };
      case 'connecting':
        return { icon: '⏳', color: '#0088cc', text: 'Connecting...' };
      case 'error':
        return { icon: '⚠️', color: '#e53e3e', text: 'Connection Error' };
      default:
        return { icon: '❓', color: '#666666', text: 'Unknown' };
    }
  };

  const config = getStatusConfig(status);

  return (
    <StatusBadge color={config.color}>
      <StatusIcon>{config.icon}</StatusIcon>
      <StatusText>{config.text}</StatusText>
      {lastSeen && status === 'offline' && (
        <LastSeenText>Last seen: {formatRelativeTime(lastSeen)}</LastSeenText>
      )}
    </StatusBadge>
  );
};
```

### 2.2 Security Level Indicators

#### Visual Security Badges
```
🔐 Basic      - Password only
🛡️ 2FA        - Two-factor authentication
🔑 YubiKey     - Hardware key protected
🏢 Enterprise - Full enterprise security
⚠️ Insecure   - Security issues detected
```

#### Implementation
```typescript
const SecurityBadge: React.FC<{ level: SecurityLevel }> = ({ level }) => {
  const securityConfig = {
    basic: { icon: '🔐', color: '#666666', text: 'Basic' },
    twofa: { icon: '🛡️', color: '#4eaa5a', text: '2FA' },
    yubikey: { icon: '🔑', color: '#0088cc', text: 'YubiKey' },
    enterprise: { icon: '🏢', color: '#6f42c1', text: 'Enterprise' },
    insecure: { icon: '⚠️', color: '#e53e3e', text: 'Insecure' }
  };

  const config = securityConfig[level];

  return (
    <SecurityIndicator level={level}>
      <Icon>{config.icon}</Icon>
      <Text color={config.color}>{config.text}</Text>
    </SecurityIndicator>
  );
};
```

## 3. Activity Visualization

### 3.1 Usage Metrics Component

#### Visual Activity Dashboard
```
┌─Activity Dashboard─────────────────────────────────────────────┐
│ Today's Usage: 4h 23m                    📊 Activity: High     │
│ ████████████████████▒▒▒▒▒▒▒▒▒▒ 68% of daily average          │
│                                                                │
│ Messages Sent: 47        Messages Received: 123              │
│ Calls Made: 3           Calls Received: 7                    │
│ Files Shared: 12        Groups Active: 8                     │
│                                                                │
│ Peak Hours: 9-11 AM, 2-4 PM                                  │
│ ┌─Hour─┬─Activity─┬─Hour─┬─Activity─┬─Hour─┬─Activity─┐       │
│ │ 9AM │ ████████ │ 1PM │ ████     │ 5PM │ ██       │       │
│ │10AM │ ████████ │ 2PM │ ████████ │ 6PM │ ████     │       │
│ │11AM │ ████████ │ 3PM │ ████████ │ 7PM │ ██       │       │
│ │12PM │ ████     │ 4PM │ ████████ │ 8PM │ ██       │       │
│ └─────┴─────────┴─────┴─────────┴─────┴─────────┘       │
└────────────────────────────────────────────────────────────────┘
```

#### React Component
```typescript
interface ActivityMetrics {
  dailyUsage: number; // minutes
  messagesData: { sent: number; received: number };
  callsData: { made: number; received: number };
  filesShared: number;
  activeGroups: number;
  hourlyActivity: Array<{ hour: number; activity: number }>;
  activityLevel: 'low' | 'medium' | 'high';
}

const ActivityDashboard: React.FC<{ metrics: ActivityMetrics }> = ({ metrics }) => {
  const formatUsageTime = (minutes: number) => {
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    return `${hours}h ${mins}m`;
  };

  const getActivityColor = (level: string) => {
    const colors = { low: '#fab23c', medium: '#4eaa5a', high: '#0088cc' };
    return colors[level] || '#666666';
  };

  return (
    <ActivityContainer>
      <UsageHeader>
        <UsageTime>Today's Usage: {formatUsageTime(metrics.dailyUsage)}</UsageTime>
        <ActivityLevel color={getActivityColor(metrics.activityLevel)}>
          📊 Activity: {metrics.activityLevel}
        </ActivityLevel>
      </UsageHeader>

      <UsageBar
        percentage={(metrics.dailyUsage / (8 * 60)) * 100}
        color={getActivityColor(metrics.activityLevel)}
      />

      <MetricsGrid>
        <MetricItem>
          <MetricLabel>Messages Sent</MetricLabel>
          <MetricValue>{metrics.messagesData.sent}</MetricValue>
        </MetricItem>
        <MetricItem>
          <MetricLabel>Messages Received</MetricLabel>
          <MetricValue>{metrics.messagesData.received}</MetricValue>
        </MetricItem>
        {/* Additional metrics... */}
      </MetricsGrid>

      <HourlyChart data={metrics.hourlyActivity} />
    </ActivityContainer>
  );
};
```

### 3.2 Unread Message Indicators

#### Badge Component System
```typescript
const UnreadBadge: React.FC<{ count: number; maxDisplay?: number }> = ({
  count,
  maxDisplay = 99
}) => {
  const displayCount = count > maxDisplay ? `${maxDisplay}+` : count.toString();
  const isHighCount = count > 10;

  return (
    <Badge
      variant={isHighCount ? 'high' : 'normal'}
      pulse={count > 0}
    >
      🔔 {displayCount}
    </Badge>
  );
};

// Usage patterns:
// 🔔 5      - Normal unread count
// 🔔 99+    - High unread count (capped display)
// 🔔        - Empty state (no number)
```

## 4. Search and Filter Components

### 4.1 Advanced Search Interface

#### Search Bar with Filters
```
┌─Search & Filter─────────────────────────────────────────────────┐
│ 🔍 [Search accounts, usernames, phone numbers...]     [⚙️ Filters]│
│                                                                 │
│ Quick Filters:                                                  │
│ [🟢 Online] [💼 Work] [⭐ Favorites] [🔔 Unread] [📱 Mobile]      │
│                                                                 │
│ Advanced Filters: ▼                                            │
│ ┌─Status─────┐ ┌─Type─────┐ ┌─Last Active─┐ ┌─Security─────┐  │
│ │☑️ Online   │ │☑️ Personal│ │☑️ Today     │ │☑️ 2FA       │  │
│ │☑️ Away     │ │☑️ Business│ │☐ This Week │ │☑️ YubiKey   │  │
│ │☐ Offline  │ │☐ Bot     │ │☐ This Month│ │☐ Basic     │  │
│ └───────────┘ └─────────┘ └───────────┘ └─────────────┘  │
│                                                                 │
│ Sort By: [Last Active ▼] [A-Z ▼] [Unread Count ▼] [Usage ▼]    │
└─────────────────────────────────────────────────────────────────┘
```

#### Search Component Implementation
```typescript
interface SearchFilters {
  status: Array<'online' | 'away' | 'offline'>;
  accountType: Array<'personal' | 'business' | 'bot' | 'test'>;
  lastActive: Array<'today' | 'week' | 'month' | 'older'>;
  security: Array<'basic' | 'twofa' | 'yubikey' | 'enterprise'>;
  hasUnread: boolean;
  isFavorite: boolean;
  tags: string[];
}

const AccountSearchBar: React.FC<SearchBarProps> = ({
  onSearch,
  onFiltersChange,
  initialFilters
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [filters, setFilters] = useState<SearchFilters>(initialFilters);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const handleSearch = useCallback(
    debounce((term: string) => {
      onSearch(term, filters);
    }, 300),
    [filters, onSearch]
  );

  return (
    <SearchContainer>
      <SearchInput
        value={searchTerm}
        onChange={(e) => {
          setSearchTerm(e.target.value);
          handleSearch(e.target.value);
        }}
        placeholder="Search accounts, usernames, phone numbers..."
        icon="🔍"
      />

      <QuickFilters>
        <FilterChip
          active={filters.status.includes('online')}
          onClick={() => toggleFilter('status', 'online')}
        >
          🟢 Online
        </FilterChip>
        {/* More quick filters... */}
      </QuickFilters>

      {showAdvanced && (
        <AdvancedFilters
          filters={filters}
          onChange={setFilters}
        />
      )}
    </SearchContainer>
  );
};
```

### 4.2 Smart Suggestions

#### Auto-complete Component
```typescript
const AccountSuggestions: React.FC<{
  searchTerm: string;
  onSelect: (account: TelegramAccount) => void;
}> = ({ searchTerm, onSelect }) => {
  const suggestions = useAccountSuggestions(searchTerm);

  return (
    <SuggestionsDropdown>
      {suggestions.map((account) => (
        <SuggestionItem
          key={account.id}
          onClick={() => onSelect(account)}
        >
          <AccountAvatar src={account.avatarUrl} size="small" />
          <AccountInfo>
            <Username>@{account.username}</Username>
            <DisplayName>{account.displayName}</DisplayName>
            <MatchHighlight searchTerm={searchTerm} text={account.phoneNumber} />
          </AccountInfo>
          <StatusBadge status={account.status} />
        </SuggestionItem>
      ))}
    </SuggestionsDropdown>
  );
};
```

## 5. Bulk Operations Interface

### 5.1 Multi-Select Component

#### Selection Interface
```
┌─Bulk Operations───────────────────────────────────────────────┐
│ ☑️ 12 accounts selected                      [Cancel Selection]│
│                                                                │
│ Selected Actions:                                              │
│ [📤 Export Selected] [💾 Backup Selected] [📁 Archive Selected] │
│ [🏷️ Add Tags] [🔄 Sync Selected] [🗑️ Delete Selected]          │
│                                                                │
│ Quick Select:                                                  │
│ [Select All Work] [Select All Personal] [Select All Offline]  │
│ [Select Favorites] [Select Unread] [Invert Selection]         │
└────────────────────────────────────────────────────────────────┘
```

#### Implementation
```typescript
const BulkOperationsBar: React.FC<{
  selectedIds: string[];
  accounts: TelegramAccount[];
  onClearSelection: () => void;
  onBulkExport: (ids: string[]) => void;
  onBulkBackup: (ids: string[]) => void;
  onBulkArchive: (ids: string[]) => void;
  onBulkAddTags: (ids: string[], tags: string[]) => void;
  onBulkSync: (ids: string[]) => void;
  onBulkDelete: (ids: string[]) => void;
}> = ({ selectedIds, accounts, ...handlers }) => {
  const selectedCount = selectedIds.length;

  if (selectedCount === 0) return null;

  return (
    <BulkBar>
      <SelectionInfo>
        ☑️ {selectedCount} accounts selected
        <ClearButton onClick={handlers.onClearSelection}>
          Cancel Selection
        </ClearButton>
      </SelectionInfo>

      <BulkActions>
        <ActionButton onClick={() => handlers.onBulkExport(selectedIds)}>
          📤 Export Selected
        </ActionButton>
        <ActionButton onClick={() => handlers.onBulkBackup(selectedIds)}>
          💾 Backup Selected
        </ActionButton>
        <ActionButton onClick={() => handlers.onBulkArchive(selectedIds)}>
          📁 Archive Selected
        </ActionButton>
      </BulkActions>

      <QuickSelectActions>
        <QuickSelectButton onClick={() => selectByType('work')}>
          Select All Work
        </QuickSelectButton>
        <QuickSelectButton onClick={() => selectByProperty('isFavorite', true)}>
          Select Favorites
        </QuickSelectButton>
      </QuickSelectActions>
    </BulkBar>
  );
};
```

## 6. Context Menu Components

### 6.1 Account Context Menu

#### Right-click/Long-press Menu
```
┌─Account Actions────────┐
│ 🔄 Switch To          │
│ ────────────────────── │
│ ⭐ Add to Favorites   │
│ 🏷️ Edit Tags          │
│ 📝 Edit Details       │
│ ────────────────────── │
│ 📤 Export Session     │
│ 💾 Create Backup      │
│ 🔄 Sync with Server   │
│ ────────────────────── │
│ ⚙️ Account Settings   │
│ 🔐 Security Settings  │
│ ────────────────────── │
│ 📁 Archive Account    │
│ 🗑️ Remove Account     │
└────────────────────────┘
```

#### Context Menu Implementation
```typescript
const AccountContextMenu: React.FC<{
  account: TelegramAccount;
  position: { x: number; y: number };
  onClose: () => void;
  actions: AccountActions;
}> = ({ account, position, onClose, actions }) => {
  const menuItems = [
    {
      icon: '🔄',
      label: 'Switch To',
      action: () => actions.switchTo(account.id),
      disabled: account.status === 'offline'
    },
    { type: 'separator' },
    {
      icon: account.isFavorite ? '⭐' : '☆',
      label: account.isFavorite ? 'Remove from Favorites' : 'Add to Favorites',
      action: () => actions.toggleFavorite(account.id)
    },
    {
      icon: '🏷️',
      label: 'Edit Tags',
      action: () => actions.editTags(account.id)
    },
    // ... more menu items
  ];

  return (
    <ContextMenuContainer
      style={{ left: position.x, top: position.y }}
      onClickOutside={onClose}
    >
      {menuItems.map((item, index) =>
        item.type === 'separator' ? (
          <MenuSeparator key={index} />
        ) : (
          <MenuItem
            key={index}
            disabled={item.disabled}
            onClick={() => {
              item.action();
              onClose();
            }}
          >
            <MenuIcon>{item.icon}</MenuIcon>
            <MenuLabel>{item.label}</MenuLabel>
          </MenuItem>
        )
      )}
    </ContextMenuContainer>
  );
};
```

## 7. Import/Export Visualization

### 7.1 Import Progress Component

#### Import Wizard Interface
```
┌─Import Telegram Sessions──────────────────────────────────────┐
│ Step 2 of 4: Importing Sessions                               │
│ ████████████████████▒▒▒▒▒▒▒▒▒▒ 67% Complete                  │
│                                                               │
│ ✓ Scanned session directory (/home/user/.telegram)           │
│ ✓ Found 23 valid session files                               │
│ ✓ Verified file integrity (23/23 passed)                     │
│ ⏳ Importing session metadata...                              │
│ ⏸️ Setting up encryption                                       │
│ ⏸️ Creating account profiles                                   │
│                                                               │
│ Current: Processing @businessaccount.session                  │
│ ┌─────────────────────────────────────────────────────────┐   │
│ │ 👤 @businessaccount                               🟢   │   │
│ │ Business Account Ltd.                                   │   │
│ │ +1-555-0123 • Created: Jan 15, 2024                   │   │
│ │ 🔐 2FA Detected • 📱 Mobile sessions found             │   │
│ │ ☑️ Import this account                                  │   │
│ └─────────────────────────────────────────────────────────┘   │
│                                                               │
│ Estimated time remaining: 2 minutes 30 seconds               │
│ [Pause] [Cancel Import]                                       │
└───────────────────────────────────────────────────────────────┘
```

### 7.2 Export Configuration Component

#### Export Options Interface
```
┌─Export Telegram Sessions─────────────────────────────────────┐
│ Export Configuration                                         │
│                                                              │
│ Accounts to Export: ☑️ 12 selected accounts                 │
│ [Select All] [Select None] [Select by Type ▼]               │
│                                                              │
│ Export Format:                                               │
│ ◉ TSM Archive (.tsm) - Recommended                          │
│ ○ Telegram Session Files (.session)                         │
│ ○ JSON Metadata Only                                         │
│ ○ Combined Archive (sessions + metadata)                     │
│                                                              │
│ Security Options:                                            │
│ ☑️ Encrypt export with AES-256-GCM                          │
│ ☑️ Include integrity checksums                               │
│ ☑️ Sign with YubiKey (requires touch)                       │
│ ☐ Include chat history                                       │
│ ☐ Include media files                                        │
│                                                              │
│ Output Location:                                             │
│ 📁 /home/user/Downloads/tsm-export-2024-01-15/              │
│ [📁 Browse] [☁️ Cloud Upload] [📱 Send to Mobile]            │
│                                                              │
│ Estimated export size: 45.7 MB                              │
│ [Start Export] [Save Configuration] [Cancel]                │
└──────────────────────────────────────────────────────────────┘
```

## 8. Mobile-Specific Components

### 8.1 Swipe Gesture Cards

#### Android Swipe Card Implementation
```kotlin
@Composable
fun SwipeableAccountCard(
    account: TelegramAccount,
    onSwitch: () -> Unit,
    onFavorite: () -> Unit,
    onArchive: () -> Unit,
    modifier: Modifier = Modifier
) {
    val swipeState = rememberSwipeableState(0)
    val anchors = mapOf(
        -300f to -1, // Left swipe (archive)
        0f to 0,     // Center (default)
        300f to 1    // Right swipe (favorite)
    )

    Box(
        modifier = modifier
            .swipeable(
                state = swipeState,
                anchors = anchors,
                thresholds = { _, _ -> FractionalThreshold(0.3f) },
                orientation = Orientation.Horizontal
            )
    ) {
        // Background actions
        SwipeBackground(
            swipeValue = swipeState.offset.value,
            onFavorite = onFavorite,
            onArchive = onArchive
        )

        // Main card content
        Card(
            modifier = Modifier.offset(x = swipeState.offset.value.dp),
            onClick = onSwitch
        ) {
            CompactAccountCardContent(account = account)
        }
    }

    // Handle swipe completion
    LaunchedEffect(swipeState.currentValue) {
        when (swipeState.currentValue) {
            -1 -> {
                onArchive()
                swipeState.snapTo(0)
            }
            1 -> {
                onFavorite()
                swipeState.snapTo(0)
            }
        }
    }
}
```

### 8.2 Pull-to-Refresh Implementation

#### Mobile Refresh Component
```kotlin
@Composable
fun AccountListWithRefresh(
    accounts: List<TelegramAccount>,
    isRefreshing: Boolean,
    onRefresh: () -> Unit,
    modifier: Modifier = Modifier
) {
    val pullRefreshState = rememberPullRefreshState(
        refreshing = isRefreshing,
        onRefresh = onRefresh
    )

    Box(
        modifier = modifier.pullRefresh(pullRefreshState)
    ) {
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            items(accounts) { account ->
                SwipeableAccountCard(
                    account = account,
                    onSwitch = { /* handle switch */ },
                    onFavorite = { /* handle favorite */ },
                    onArchive = { /* handle archive */ }
                )
            }
        }

        PullRefreshIndicator(
            refreshing = isRefreshing,
            state = pullRefreshState,
            modifier = Modifier.align(Alignment.TopCenter)
        )
    }
}
```

## 9. Component Testing Specifications

### 9.1 Visual Regression Tests

#### Screenshot Test Configuration
```typescript
// Component visual tests
describe('Account Card Components', () => {
  test('CompactAccountCard renders correctly', async () => {
    const mockAccount: TelegramAccount = {
      id: 'test-1',
      username: 'testuser',
      displayName: 'Test User',
      phoneNumber: '+1-555-0123',
      status: 'online',
      accountType: 'personal',
      tags: ['work', 'client'],
      isFavorite: true,
      lastSeen: new Date(),
      securityLevel: 'yubikey'
    };

    const { container } = render(
      <CompactAccountCard
        account={mockAccount}
        isActive={false}
        unreadCount={5}
        lastActivity={new Date()}
        onSwitch={jest.fn()}
        onOptions={jest.fn()}
      />
    );

    expect(container).toMatchSnapshot();
  });

  test('StatusIndicator shows correct visual states', async () => {
    const statuses: AccountStatus[] = ['online', 'away', 'offline', 'connecting', 'error'];

    for (const status of statuses) {
      const { container } = render(
        <StatusIndicator status={status} lastSeen={new Date()} />
      );

      expect(container).toMatchSnapshot(`status-${status}`);
    }
  });
});
```

### 9.2 Interaction Tests

#### User Interaction Test Suite
```typescript
describe('Account Card Interactions', () => {
  test('handles switch action correctly', async () => {
    const mockOnSwitch = jest.fn();
    const { getByText } = render(
      <CompactAccountCard {...mockProps} onSwitch={mockOnSwitch} />
    );

    fireEvent.click(getByText('Switch'));
    expect(mockOnSwitch).toHaveBeenCalledWith(mockProps.account.id);
  });

  test('context menu appears on right click', async () => {
    const { container, getByText } = render(
      <CompactAccountCard {...mockProps} />
    );

    fireEvent.contextMenu(container.firstChild);
    await waitFor(() => {
      expect(getByText('Switch To')).toBeInTheDocument();
      expect(getByText('Add to Favorites')).toBeInTheDocument();
    });
  });
});
```

## 10. Performance Optimization

### 10.1 Virtualization for Large Lists

#### React Window Implementation
```typescript
const VirtualizedAccountList: React.FC<{
  accounts: TelegramAccount[];
  height: number;
}> = ({ accounts, height }) => {
  const Row = ({ index, style }: { index: number; style: React.CSSProperties }) => (
    <div style={style}>
      <CompactAccountCard
        account={accounts[index]}
        // ... other props
      />
    </div>
  );

  return (
    <FixedSizeList
      height={height}
      itemCount={accounts.length}
      itemSize={80} // Height of each account card
      overscanCount={5} // Render 5 extra items outside viewport
    >
      {Row}
    </FixedSizeList>
  );
};
```

### 10.2 Memoization Strategy

#### Optimized Component Rendering
```typescript
const CompactAccountCard = React.memo<CompactAccountCardProps>(
  ({ account, isActive, unreadCount, lastActivity, onSwitch, onOptions }) => {
    // Component implementation
  },
  (prevProps, nextProps) => {
    // Custom comparison for performance
    return (
      prevProps.account.id === nextProps.account.id &&
      prevProps.isActive === nextProps.isActive &&
      prevProps.unreadCount === nextProps.unreadCount &&
      prevProps.lastActivity.getTime() === nextProps.lastActivity.getTime()
    );
  }
);
```

This comprehensive component specification provides the foundation for building intuitive, high-performance Telegram account visualization and management interfaces that scale effectively across desktop and mobile platforms while maintaining excellent user experience standards.