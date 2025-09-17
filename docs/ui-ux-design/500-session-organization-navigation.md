# 500-Session Organization and Navigation Design

## Overview

This document defines the comprehensive organization and navigation system for managing 500+ Telegram sessions within TSM Phase 5. The design focuses on scalable hierarchical organization, intelligent categorization, powerful search capabilities, and efficient bulk operations to make managing hundreds of accounts intuitive and efficient.

## 1. Hierarchical Organization Structure

### 1.1 Multi-Level Category System

#### Primary Organization Hierarchy
```
📁 All Accounts (500)
├── 🟢 Active Accounts (250)
│   ├── 💼 Work & Business (120)
│   │   ├── 👥 Clients (50)
│   │   │   ├── 🏢 Enterprise Clients (20)
│   │   │   ├── 🏪 SMB Clients (18)
│   │   │   └── 👤 Individual Clients (12)
│   │   ├── 🏢 Internal Teams (35)
│   │   │   ├── 🔧 Development Team (12)
│   │   │   ├── 📊 Marketing Team (8)
│   │   │   ├── 💰 Sales Team (10)
│   │   │   └── 🛠️ Operations Team (5)
│   │   ├── 👔 Management (20)
│   │   │   ├── 🎯 C-Level (5)
│   │   │   ├── 📈 Directors (8)
│   │   │   └── 👥 Team Leads (7)
│   │   └── 🤝 External Partners (15)
│   │       ├── 🏭 Vendors (8)
│   │       └── 🔗 Integrators (7)
│   ├── 🏠 Personal (80)
│   │   ├── 👨‍👩‍👧‍👦 Family (20)
│   │   │   ├── 👨‍👩‍👧‍👦 Immediate Family (8)
│   │   │   ├── 👴👵 Extended Family (7)
│   │   │   └── 👶 Family Groups (5)
│   │   ├── 👥 Friends (35)
│   │   │   ├── 🎓 School Friends (12)
│   │   │   ├── 🏢 Work Friends (10)
│   │   │   ├── 🏠 Neighbors (8)
│   │   │   └── 🎮 Hobby Friends (5)
│   │   ├── 🌐 Communities (25)
│   │   │   ├── 💻 Tech Communities (10)
│   │   │   ├── 🎨 Creative Communities (8)
│   │   │   └── 🏃‍♂️ Sports/Health (7)
│   ├── 🧪 Testing & Development (50)
│   │   ├── 🤖 Bot Testing (20)
│   │   ├── 🔧 API Testing (15)
│   │   ├── 🎛️ Feature Testing (10)
│   │   └── 🐛 Bug Reproduction (5)
├── 📁 Archived Accounts (200)
│   ├── 📂 Recently Archived (50)
│   ├── 📂 Project Completed (80)
│   ├── 📂 Relationship Ended (40)
│   └── 📂 Long-term Archive (30)
├── ⏱️ Temporary Accounts (30)
│   ├── 🎯 Single Purpose (15)
│   ├── 🕐 Time-limited (10)
│   └── 🔒 Secure Operations (5)
└── 💾 Backup & Recovery (20)
    ├── 🔄 Active Backups (15)
    └── 🗄️ Historical Backups (5)
```

### 1.2 Dynamic Category Management

#### Category Management Interface
```typescript
interface CategoryNode {
  id: string;
  name: string;
  icon: string;
  color: string;
  parentId?: string;
  children: CategoryNode[];
  accountCount: number;
  unreadCount: number;
  lastActivity: Date;
  isExpanded: boolean;
  sortOrder: number;
  metadata: {
    description?: string;
    tags: string[];
    createdAt: Date;
    updatedAt: Date;
    isCustom: boolean;
    autoAssignRules: AutoAssignRule[];
  };
}

interface AutoAssignRule {
  id: string;
  name: string;
  conditions: CategoryCondition[];
  action: 'assign' | 'suggest' | 'notify';
  priority: number;
  isEnabled: boolean;
}

interface CategoryCondition {
  field: 'username' | 'displayName' | 'phoneNumber' | 'tags' | 'activityPattern' | 'messageContent';
  operator: 'contains' | 'startsWith' | 'endsWith' | 'matches' | 'equals' | 'greaterThan' | 'lessThan';
  value: string | number;
  caseSensitive?: boolean;
}
```

#### React Component for Category Tree
```typescript
const CategoryTreeView: React.FC<{
  categories: CategoryNode[];
  selectedCategoryId?: string;
  onCategorySelect: (categoryId: string) => void;
  onCategoryCreate: (parentId?: string) => void;
  onCategoryEdit: (categoryId: string) => void;
  onCategoryDelete: (categoryId: string) => void;
  onAccountMove: (accountId: string, toCategoryId: string) => void;
}> = ({
  categories,
  selectedCategoryId,
  onCategorySelect,
  onCategoryCreate,
  onCategoryEdit,
  onCategoryDelete,
  onAccountMove
}) => {
  const [draggedItem, setDraggedItem] = useState<DraggedItem | null>(null);
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(new Set());

  const handleDrop = (e: React.DragEvent, targetCategoryId: string) => {
    e.preventDefault();

    if (draggedItem?.type === 'account') {
      onAccountMove(draggedItem.id, targetCategoryId);
    }

    setDraggedItem(null);
  };

  const toggleCategory = (categoryId: string) => {
    const newExpanded = new Set(expandedCategories);
    if (newExpanded.has(categoryId)) {
      newExpanded.delete(categoryId);
    } else {
      newExpanded.add(categoryId);
    }
    setExpandedCategories(newExpanded);
  };

  const renderCategoryNode = (category: CategoryNode, depth: number = 0): React.ReactNode => {
    const isExpanded = expandedCategories.has(category.id);
    const hasChildren = category.children.length > 0;
    const isSelected = category.id === selectedCategoryId;

    return (
      <CategoryNodeContainer key={category.id} depth={depth}>
        <CategoryHeader
          isSelected={isSelected}
          onClick={() => onCategorySelect(category.id)}
          onDrop={(e) => handleDrop(e, category.id)}
          onDragOver={(e) => e.preventDefault()}
        >
          <CategoryExpandButton
            visible={hasChildren}
            isExpanded={isExpanded}
            onClick={(e) => {
              e.stopPropagation();
              toggleCategory(category.id);
            }}
          >
            {hasChildren ? (isExpanded ? '▼' : '▶') : ''}
          </CategoryExpandButton>

          <CategoryIcon color={category.color}>
            {category.icon}
          </CategoryIcon>

          <CategoryName>{category.name}</CategoryName>

          <CategoryStats>
            <AccountCount>{category.accountCount}</AccountCount>
            {category.unreadCount > 0 && (
              <UnreadBadge>{category.unreadCount}</UnreadBadge>
            )}
          </CategoryStats>

          <CategoryActions>
            <ActionButton
              onClick={(e) => {
                e.stopPropagation();
                onCategoryCreate(category.id);
              }}
              title="Add subcategory"
            >
              ➕
            </ActionButton>
            <ActionButton
              onClick={(e) => {
                e.stopPropagation();
                onCategoryEdit(category.id);
              }}
              title="Edit category"
            >
              ✏️
            </ActionButton>
            {category.metadata.isCustom && (
              <ActionButton
                onClick={(e) => {
                  e.stopPropagation();
                  onCategoryDelete(category.id);
                }}
                title="Delete category"
                danger
              >
                🗑️
              </ActionButton>
            )}
          </CategoryActions>
        </CategoryHeader>

        {isExpanded && hasChildren && (
          <CategoryChildren>
            {category.children
              .sort((a, b) => a.sortOrder - b.sortOrder)
              .map(child => renderCategoryNode(child, depth + 1))}
          </CategoryChildren>
        )}
      </CategoryNodeContainer>
    );
  };

  return (
    <CategoryTreeContainer>
      <TreeHeader>
        <TreeTitle>Account Categories</TreeTitle>
        <HeaderActions>
          <CreateCategoryButton onClick={() => onCategoryCreate()}>
            ➕ New Category
          </CreateCategoryButton>
          <TreeOptionsButton>⚙️</TreeOptionsButton>
        </HeaderActions>
      </TreeHeader>

      <TreeContent>
        {categories.map(category => renderCategoryNode(category))}
      </TreeContent>

      <TreeFooter>
        <FooterStats>
          Total: {categories.reduce((sum, cat) => sum + cat.accountCount, 0)} accounts
        </FooterStats>
      </TreeFooter>
    </CategoryTreeContainer>
  );
};
```

## 2. Smart Filtering and Search System

### 2.1 Advanced Multi-Field Search

#### Comprehensive Search Interface
```
┌─Advanced Search & Filter System───────────────────────────────────┐
│ ┌─Main Search Bar─────────────────────────────────────────────────┐ │
│ │ 🔍 [Search across all fields...                      ] [🎯 AI] │ │
│ │ Recent: "work clients", "personal family", "bot test"          │ │
│ └────────────────────────────────────────────────────────────────┘ │
│ ┌─Quick Filters───────────────────────────────────────────────────┐ │
│ │ [🟢 Online] [🔔 Unread] [⭐ Favorites] [💼 Work] [🏠 Personal]   │ │
│ │ [🤖 Bots] [📱 Mobile] [💻 Desktop] [🕐 Recent] [📁 Archived]     │ │
│ └────────────────────────────────────────────────────────────────┘ │
│ ┌─Advanced Filters▼───────────────────────────────────────────────┐ │
│ │ ┌─Account Info─┐ ┌─Activity─────┐ ┌─Messages─────┐ ┌─Time────┐   │ │
│ │ │☑️ Has Avatar │ │☑️ Active Today│ │☑️ Has Unread │ │☑️ Today │   │ │
│ │ │☐ Verified   │ │☐ Used This Wk│ │☐ High Volume│ │☐ Week  │   │ │
│ │ │☐ Premium    │ │☐ Idle 30+ Days│ │☐ Media Msgs │ │☐ Month │   │ │
│ │ │☐ Bot        │ │☐ Never Used  │ │☐ Voice Msgs │ │☐ Custom│   │ │
│ │ └─────────────┘ └─────────────┘ └─────────────┘ └─────────┘   │ │
│ │ ┌─Security─────┐ ┌─Location─────┐ ┌─Performance──┐ ┌─Tags────┐   │ │
│ │ │☑️ 2FA Enabled│ │☑️ Local      │ │☑️ Fast Switch│ │work     │   │ │
│ │ │☑️ YubiKey    │ │☐ Regional   │ │☐ Slow Switch │ │client   │   │ │
│ │ │☐ Basic Auth │ │☐ Global     │ │☐ Error Prone │ │family   │   │ │
│ │ │☐ Session Exp│ │☐ VPN        │ │☐ High Memory │ │testing  │   │ │
│ │ └─────────────┘ └─────────────┘ └─────────────┘ └─────────┘   │ │
│ └────────────────────────────────────────────────────────────────┘ │
│ ┌─Sort Options────────────────────────────────────────────────────┐ │
│ │ Primary: [Last Active ▼] Secondary: [Unread Count ▼] [A-Z ▼]   │ │
│ └────────────────────────────────────────────────────────────────┘ │
│ ┌─Search Results─────────────────────────── 147 matches ────────┐ │
│ │ Showing results 1-25 of 147 • Load time: 23ms                  │ │
│ └────────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────┘
```

#### Search Engine Implementation
```typescript
class AdvancedSearchEngine {
  private searchIndex: SearchIndex;
  private filterEngine: FilterEngine;
  private queryParser: QueryParser;

  constructor() {
    this.searchIndex = new SearchIndex();
    this.filterEngine = new FilterEngine();
    this.queryParser = new QueryParser();
  }

  async search(query: SearchQuery): Promise<SearchResult> {
    const startTime = performance.now();

    try {
      // Parse natural language query
      const parsedQuery = await this.queryParser.parse(query.text);

      // Combine text search with filters
      const textResults = await this.performTextSearch(parsedQuery);
      const filteredResults = await this.applyFilters(textResults, query.filters);

      // Apply sorting
      const sortedResults = await this.applySorting(filteredResults, query.sort);

      // Paginate results
      const paginatedResults = this.paginateResults(sortedResults, query.pagination);

      const searchTime = performance.now() - startTime;

      return {
        results: paginatedResults,
        totalCount: sortedResults.length,
        searchTime,
        query: parsedQuery,
        suggestions: await this.generateSuggestions(query.text, filteredResults)
      };

    } catch (error) {
      console.error('Search failed:', error);
      return {
        results: [],
        totalCount: 0,
        searchTime: performance.now() - startTime,
        error: error.message
      };
    }
  }

  private async performTextSearch(parsedQuery: ParsedQuery): Promise<TelegramAccount[]> {
    const searches = await Promise.all([
      this.searchByUsername(parsedQuery.terms),
      this.searchByDisplayName(parsedQuery.terms),
      this.searchByPhoneNumber(parsedQuery.terms),
      this.searchByTags(parsedQuery.terms),
      this.searchByNotes(parsedQuery.terms),
      this.searchByMessageContent(parsedQuery.terms)
    ]);

    // Combine and deduplicate results with scoring
    const combinedResults = new Map<string, ScoredAccount>();

    searches.forEach((searchResults, searchType) => {
      searchResults.forEach(account => {
        const existing = combinedResults.get(account.id);
        const typeWeight = this.getSearchTypeWeight(searchType);
        const score = account.searchScore * typeWeight;

        if (existing) {
          existing.totalScore += score;
          existing.matchTypes.push(searchType);
        } else {
          combinedResults.set(account.id, {
            account,
            totalScore: score,
            matchTypes: [searchType]
          });
        }
      });
    });

    // Sort by combined score and return accounts
    return Array.from(combinedResults.values())
      .sort((a, b) => b.totalScore - a.totalScore)
      .map(result => result.account);
  }

  private async searchByUsername(terms: string[]): Promise<ScoredAccount[]> {
    return this.searchIndex.searchField('username', terms, {
      fuzzyThreshold: 0.8,
      prefixBoost: 2.0,
      exactMatchBoost: 3.0
    });
  }

  private async searchByDisplayName(terms: string[]): Promise<ScoredAccount[]> {
    return this.searchIndex.searchField('displayName', terms, {
      fuzzyThreshold: 0.7,
      prefixBoost: 1.5,
      exactMatchBoost: 2.0
    });
  }

  private async searchByTags(terms: string[]): Promise<ScoredAccount[]> {
    return this.searchIndex.searchField('tags', terms, {
      fuzzyThreshold: 0.9,
      exactMatchBoost: 2.5
    });
  }

  private getSearchTypeWeight(searchType: number): number {
    const weights = {
      0: 1.0, // username
      1: 0.8, // displayName
      2: 0.9, // phoneNumber
      3: 0.7, // tags
      4: 0.5, // notes
      5: 0.3  // messageContent
    };
    return weights[searchType] || 0.5;
  }
}
```

### 2.2 AI-Powered Smart Search

#### Natural Language Query Processing
```typescript
class SmartQueryProcessor {
  private nlpProcessor: NLPProcessor;
  private intentClassifier: IntentClassifier;

  async processNaturalLanguageQuery(query: string): Promise<SmartQuery> {
    // Extract entities and intent
    const entities = await this.nlpProcessor.extractEntities(query);
    const intent = await this.intentClassifier.classify(query);

    // Convert to structured query
    const structuredQuery = await this.convertToStructuredQuery(entities, intent);

    return {
      originalQuery: query,
      intent,
      entities,
      structuredQuery,
      confidence: this.calculateConfidence(entities, intent)
    };
  }

  private async convertToStructuredQuery(
    entities: ExtractedEntity[],
    intent: QueryIntent
  ): Promise<StructuredQuery> {
    const query: StructuredQuery = {
      text: '',
      filters: {
        status: [],
        accountType: [],
        lastActive: [],
        security: [],
        hasUnread: false,
        isFavorite: false,
        tags: []
      },
      sort: {
        primary: 'lastActive',
        secondary: 'username',
        direction: 'desc'
      }
    };

    // Process time entities
    const timeEntities = entities.filter(e => e.type === 'time');
    if (timeEntities.length > 0) {
      query.filters.lastActive = this.convertTimeEntities(timeEntities);
    }

    // Process account type entities
    const typeEntities = entities.filter(e => e.type === 'accountType');
    if (typeEntities.length > 0) {
      query.filters.accountType = typeEntities.map(e => e.value as AccountType);
    }

    // Process status entities
    const statusEntities = entities.filter(e => e.type === 'status');
    if (statusEntities.length > 0) {
      query.filters.status = statusEntities.map(e => e.value as AccountStatus);
    }

    // Process special keywords
    if (entities.some(e => e.value === 'unread' || e.value === 'messages')) {
      query.filters.hasUnread = true;
    }

    if (entities.some(e => e.value === 'favorite' || e.value === 'starred')) {
      query.filters.isFavorite = true;
    }

    // Extract remaining text for general search
    const processedTokens = new Set();
    entities.forEach(entity => {
      entity.tokens.forEach(token => processedTokens.add(token));
    });

    const remainingText = query.text
      .split(' ')
      .filter(word => !processedTokens.has(word.toLowerCase()))
      .join(' ');

    query.text = remainingText;

    return query;
  }

  // Example natural language queries:
  // "show me work accounts with unread messages"
  // "find personal accounts used this week"
  // "clients that are online and have 2FA"
  // "bot accounts created last month"
  // "favorite accounts with high activity"
}
```

## 3. Visual Organization Layouts

### 3.1 Grid View with Smart Grouping

#### Adaptive Grid Layout
```typescript
const AdaptiveAccountGrid: React.FC<{
  accounts: TelegramAccount[];
  groupBy: GroupingMode;
  viewMode: ViewMode;
  itemsPerPage: number;
}> = ({ accounts, groupBy, viewMode, itemsPerPage }) => {
  const [gridColumns, setGridColumns] = useState(5);
  const [cardSize, setCardSize] = useState<CardSize>('medium');

  const groupedAccounts = useMemo(() => {
    return groupAccountsBy(accounts, groupBy);
  }, [accounts, groupBy]);

  const calculateOptimalLayout = useCallback((containerWidth: number) => {
    const minCardWidth = cardSize === 'small' ? 180 : cardSize === 'medium' ? 220 : 280;
    const optimalColumns = Math.max(1, Math.floor(containerWidth / minCardWidth));
    setGridColumns(Math.min(optimalColumns, 8)); // Max 8 columns
  }, [cardSize]);

  useEffect(() => {
    const resizeObserver = new ResizeObserver(entries => {
      const containerWidth = entries[0].contentRect.width;
      calculateOptimalLayout(containerWidth);
    });

    const container = document.getElementById('account-grid-container');
    if (container) {
      resizeObserver.observe(container);
    }

    return () => resizeObserver.disconnect();
  }, [calculateOptimalLayout]);

  return (
    <GridContainer id="account-grid-container">
      <GridHeader>
        <ViewControls>
          <GroupingSelector
            value={groupBy}
            onChange={setGroupBy}
            options={[
              { value: 'none', label: 'No Grouping' },
              { value: 'status', label: 'By Status' },
              { value: 'type', label: 'By Type' },
              { value: 'category', label: 'By Category' },
              { value: 'lastActive', label: 'By Activity' },
              { value: 'unreadCount', label: 'By Unread Count' }
            ]}
          />

          <CardSizeSelector
            value={cardSize}
            onChange={setCardSize}
            options={[
              { value: 'small', label: '🔳 Small' },
              { value: 'medium', label: '🔲 Medium' },
              { value: 'large', label: '⬜ Large' }
            ]}
          />

          <LayoutModeSelector
            value={viewMode}
            onChange={setViewMode}
            options={[
              { value: 'compact', label: '📄 Compact' },
              { value: 'cards', label: '🗃️ Cards' },
              { value: 'tiles', label: '⊞ Tiles' }
            ]}
          />
        </ViewControls>

        <GridStats>
          Showing {accounts.length} accounts in {Object.keys(groupedAccounts).length} groups
        </GridStats>
      </GridHeader>

      <GridContent>
        {Object.entries(groupedAccounts).map(([groupKey, groupAccounts]) => (
          <AccountGroup key={groupKey}>
            <GroupHeader>
              <GroupTitle>{formatGroupTitle(groupKey, groupBy)}</GroupTitle>
              <GroupStats>
                {groupAccounts.length} accounts
                {groupAccounts.filter(a => a.unreadCount > 0).length > 0 && (
                  <UnreadIndicator>
                    🔔 {groupAccounts.reduce((sum, a) => sum + a.unreadCount, 0)} unread
                  </UnreadIndicator>
                )}
              </GroupStats>
            </GroupHeader>

            <AccountGrid columns={gridColumns}>
              {groupAccounts.map(account => (
                <AccountCard
                  key={account.id}
                  account={account}
                  size={cardSize}
                  viewMode={viewMode}
                  onSelect={() => selectAccount(account.id)}
                  onSwitch={() => switchToAccount(account.id)}
                  onEdit={() => editAccount(account.id)}
                />
              ))}
            </AccountGrid>
          </AccountGroup>
        ))}
      </GridContent>
    </GridContainer>
  );
};
```

### 3.2 List View with Virtual Scrolling

#### High-Performance List Implementation
```typescript
const VirtualizedAccountList: React.FC<{
  accounts: TelegramAccount[];
  height: number;
  onAccountSelect: (accountId: string) => void;
  onAccountSwitch: (accountId: string) => void;
}> = ({ accounts, height, onAccountSelect, onAccountSwitch }) => {
  const [listMode, setListMode] = useState<ListMode>('comfortable');
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());

  const getItemHeight = useCallback((mode: ListMode): number => {
    switch (mode) {
      case 'compact': return 48;
      case 'comfortable': return 80;
      case 'spacious': return 120;
      default: return 80;
    }
  }, []);

  const itemHeight = getItemHeight(listMode);

  const Row = ({ index, style }: { index: number; style: React.CSSProperties }) => {
    const account = accounts[index];
    const isSelected = selectedIds.has(account.id);

    return (
      <div style={style}>
        <AccountListItem
          account={account}
          mode={listMode}
          isSelected={isSelected}
          onSelect={() => {
            const newSelected = new Set(selectedIds);
            if (isSelected) {
              newSelected.delete(account.id);
            } else {
              newSelected.add(account.id);
            }
            setSelectedIds(newSelected);
            onAccountSelect(account.id);
          }}
          onSwitch={() => onAccountSwitch(account.id)}
          onToggleSelect={(selected) => {
            const newSelected = new Set(selectedIds);
            if (selected) {
              newSelected.add(account.id);
            } else {
              newSelected.delete(account.id);
            }
            setSelectedIds(newSelected);
          }}
        />
      </div>
    );
  };

  return (
    <ListContainer>
      <ListHeader>
        <ListModeSelector
          value={listMode}
          onChange={setListMode}
          options={[
            { value: 'compact', label: '⚌ Compact' },
            { value: 'comfortable', label: '☰ Comfortable' },
            { value: 'spacious', label: '☷ Spacious' }
          ]}
        />

        {selectedIds.size > 0 && (
          <BulkActionsBar
            selectedCount={selectedIds.size}
            onClearSelection={() => setSelectedIds(new Set())}
            onBulkAction={(action) => handleBulkAction(action, Array.from(selectedIds))}
          />
        )}
      </ListHeader>

      <FixedSizeList
        height={height}
        itemCount={accounts.length}
        itemSize={itemHeight}
        overscanCount={10}
        width="100%"
      >
        {Row}
      </FixedSizeList>
    </ListContainer>
  );
};

const AccountListItem: React.FC<{
  account: TelegramAccount;
  mode: ListMode;
  isSelected: boolean;
  onSelect: () => void;
  onSwitch: () => void;
  onToggleSelect: (selected: boolean) => void;
}> = ({ account, mode, isSelected, onSelect, onSwitch, onToggleSelect }) => {
  const handleClick = (e: React.MouseEvent) => {
    if (e.ctrlKey || e.metaKey) {
      // Multi-select mode
      onToggleSelect(!isSelected);
    } else {
      onSelect();
    }
  };

  const handleDoubleClick = () => {
    onSwitch();
  };

  return (
    <ListItemContainer
      mode={mode}
      isSelected={isSelected}
      onClick={handleClick}
      onDoubleClick={handleDoubleClick}
    >
      <SelectionCheckbox
        checked={isSelected}
        onChange={onToggleSelect}
        onClick={(e) => e.stopPropagation()}
      />

      <AccountAvatar
        src={account.avatarUrl}
        size={mode === 'compact' ? 'small' : mode === 'comfortable' ? 'medium' : 'large'}
        status={account.status}
      />

      <AccountInfo mode={mode}>
        <PrimaryInfo>
          <Username>@{account.username}</Username>
          <StatusIndicator status={account.status} />
        </PrimaryInfo>

        {mode !== 'compact' && (
          <SecondaryInfo>
            <DisplayName>{account.displayName}</DisplayName>
            <PhoneNumber>{account.phoneNumber}</PhoneNumber>
          </SecondaryInfo>
        )}

        {mode === 'spacious' && (
          <TertiaryInfo>
            <Tags>
              {account.tags.slice(0, 3).map(tag => (
                <Tag key={tag}>{tag}</Tag>
              ))}
            </Tags>
            <LastActivity>
              Last active: {formatRelativeTime(account.lastActivity)}
            </LastActivity>
          </TertiaryInfo>
        )}
      </AccountInfo>

      <AccountMetrics mode={mode}>
        <UnreadCount count={account.unreadCount} />
        {mode !== 'compact' && (
          <>
            <ActivityLevel level={account.activityLevel} />
            <SecurityLevel level={account.securityLevel} />
          </>
        )}
      </AccountMetrics>

      <QuickActions>
        <ActionButton
          icon="🔄"
          tooltip="Switch to account"
          onClick={(e) => {
            e.stopPropagation();
            onSwitch();
          }}
        />
        <ActionButton
          icon="⋯"
          tooltip="More options"
          onClick={(e) => {
            e.stopPropagation();
            showContextMenu(account.id, e);
          }}
        />
      </QuickActions>
    </ListItemContainer>
  );
};
```

## 4. Bulk Operations Interface

### 4.1 Multi-Selection System

#### Advanced Selection Interface
```typescript
class BulkSelectionManager {
  private selectedIds = new Set<string>();
  private selectionHistory: SelectionHistoryItem[] = [];
  private maxHistorySize = 50;

  // Selection methods
  selectAll(accounts: TelegramAccount[]): void {
    accounts.forEach(account => this.selectedIds.add(account.id));
    this.addToHistory('select_all', { count: accounts.length });
  }

  selectNone(): void {
    const count = this.selectedIds.size;
    this.selectedIds.clear();
    this.addToHistory('select_none', { count });
  }

  selectByFilter(accounts: TelegramAccount[], filter: SelectionFilter): void {
    const matchingAccounts = accounts.filter(account => this.matchesFilter(account, filter));
    matchingAccounts.forEach(account => this.selectedIds.add(account.id));
    this.addToHistory('select_by_filter', {
      filter: filter.name,
      count: matchingAccounts.length
    });
  }

  selectByCategory(categoryId: string, accounts: TelegramAccount[]): void {
    const categoryAccounts = accounts.filter(account =>
      account.categoryId === categoryId
    );
    categoryAccounts.forEach(account => this.selectedIds.add(account.id));
    this.addToHistory('select_by_category', {
      categoryId,
      count: categoryAccounts.length
    });
  }

  selectInverse(accounts: TelegramAccount[]): void {
    const allIds = new Set(accounts.map(a => a.id));
    const newSelection = new Set<string>();

    allIds.forEach(id => {
      if (!this.selectedIds.has(id)) {
        newSelection.add(id);
      }
    });

    this.selectedIds = newSelection;
    this.addToHistory('select_inverse', { count: newSelection.size });
  }

  selectRange(startId: string, endId: string, accounts: TelegramAccount[]): void {
    const startIndex = accounts.findIndex(a => a.id === startId);
    const endIndex = accounts.findIndex(a => a.id === endId);

    if (startIndex === -1 || endIndex === -1) return;

    const start = Math.min(startIndex, endIndex);
    const end = Math.max(startIndex, endIndex);

    for (let i = start; i <= end; i++) {
      this.selectedIds.add(accounts[i].id);
    }

    this.addToHistory('select_range', { start, end, count: end - start + 1 });
  }

  // History management
  undoSelection(): boolean {
    if (this.selectionHistory.length === 0) return false;

    const lastAction = this.selectionHistory.pop()!;
    // Implement undo logic based on action type
    return true;
  }

  private addToHistory(action: string, metadata: any): void {
    this.selectionHistory.push({
      action,
      metadata,
      previousSelection: new Set(this.selectedIds),
      timestamp: Date.now()
    });

    if (this.selectionHistory.length > this.maxHistorySize) {
      this.selectionHistory.shift();
    }
  }

  private matchesFilter(account: TelegramAccount, filter: SelectionFilter): boolean {
    switch (filter.type) {
      case 'status':
        return filter.values.includes(account.status);
      case 'accountType':
        return filter.values.includes(account.accountType);
      case 'hasUnread':
        return account.unreadCount > 0;
      case 'isFavorite':
        return account.isFavorite;
      case 'lastActive':
        return this.isWithinTimeRange(account.lastActivity, filter.timeRange);
      case 'tags':
        return filter.values.some(tag => account.tags.includes(tag));
      default:
        return false;
    }
  }
}
```

### 4.2 Bulk Operations Panel

#### Comprehensive Bulk Actions Interface
```typescript
const BulkOperationsPanel: React.FC<{
  selectedAccounts: TelegramAccount[];
  onClearSelection: () => void;
  onBulkAction: (action: BulkAction) => Promise<void>;
}> = ({ selectedAccounts, onClearSelection, onBulkAction }) => {
  const [isExpanded, setIsExpanded] = useState(true);
  const [operationInProgress, setOperationInProgress] = useState<BulkAction | null>(null);
  const [operationProgress, setOperationProgress] = useState<OperationProgress | null>(null);

  const selectedCount = selectedAccounts.length;

  const bulkActions: BulkActionDefinition[] = [
    {
      id: 'export',
      label: 'Export Selected',
      icon: '📤',
      description: 'Export session files and metadata',
      category: 'data',
      requiresConfirmation: false,
      estimatedTime: selectedCount * 100 // ms per account
    },
    {
      id: 'backup',
      label: 'Create Backup',
      icon: '💾',
      description: 'Create encrypted backup of selected accounts',
      category: 'data',
      requiresConfirmation: false,
      estimatedTime: selectedCount * 200
    },
    {
      id: 'sync',
      label: 'Sync with Server',
      icon: '🔄',
      description: 'Synchronize account data with remote server',
      category: 'sync',
      requiresConfirmation: false,
      estimatedTime: selectedCount * 300
    },
    {
      id: 'addTags',
      label: 'Add Tags',
      icon: '🏷️',
      description: 'Add tags to selected accounts',
      category: 'organize',
      requiresConfirmation: false,
      requiresInput: 'tags'
    },
    {
      id: 'moveToCategory',
      label: 'Move to Category',
      icon: '📁',
      description: 'Move accounts to a different category',
      category: 'organize',
      requiresConfirmation: false,
      requiresInput: 'category'
    },
    {
      id: 'updateSecurity',
      label: 'Update Security Settings',
      icon: '🔐',
      description: 'Apply security settings to selected accounts',
      category: 'security',
      requiresConfirmation: true,
      requiresInput: 'securitySettings'
    },
    {
      id: 'archive',
      label: 'Archive Selected',
      icon: '📁',
      description: 'Move selected accounts to archive',
      category: 'organize',
      requiresConfirmation: true,
      estimatedTime: selectedCount * 50
    },
    {
      id: 'delete',
      label: 'Delete Selected',
      icon: '🗑️',
      description: 'Permanently delete selected accounts',
      category: 'dangerous',
      requiresConfirmation: true,
      isDangerous: true
    }
  ];

  const handleBulkAction = async (action: BulkActionDefinition) => {
    if (action.requiresConfirmation) {
      const confirmed = await showConfirmationDialog({
        title: `${action.label}`,
        message: `Are you sure you want to ${action.label.toLowerCase()} ${selectedCount} accounts?`,
        isDangerous: action.isDangerous
      });

      if (!confirmed) return;
    }

    let inputData: any = null;
    if (action.requiresInput) {
      inputData = await showInputDialog(action.requiresInput, selectedAccounts);
      if (!inputData) return;
    }

    setOperationInProgress(action);
    setOperationProgress({
      total: selectedCount,
      completed: 0,
      currentItem: selectedAccounts[0].username,
      startTime: Date.now()
    });

    try {
      await onBulkAction({
        actionId: action.id,
        accountIds: selectedAccounts.map(a => a.id),
        inputData,
        onProgress: (progress) => setOperationProgress(progress)
      });

      // Show success notification
      showNotification({
        type: 'success',
        title: 'Bulk Operation Complete',
        message: `Successfully ${action.label.toLowerCase()} ${selectedCount} accounts`
      });

    } catch (error) {
      showNotification({
        type: 'error',
        title: 'Bulk Operation Failed',
        message: error.message
      });
    } finally {
      setOperationInProgress(null);
      setOperationProgress(null);
    }
  };

  if (selectedCount === 0) return null;

  return (
    <BulkPanel isExpanded={isExpanded}>
      <PanelHeader>
        <SelectionInfo>
          <SelectionIcon>☑️</SelectionIcon>
          <SelectionText>
            {selectedCount} account{selectedCount !== 1 ? 's' : ''} selected
          </SelectionText>
          <SelectionDetails>
            {selectedAccounts.filter(a => a.unreadCount > 0).length > 0 && (
              <UnreadSummary>
                🔔 {selectedAccounts.reduce((sum, a) => sum + a.unreadCount, 0)} total unread
              </UnreadSummary>
            )}
          </SelectionDetails>
        </SelectionInfo>

        <PanelControls>
          <ExpandButton
            onClick={() => setIsExpanded(!isExpanded)}
            isExpanded={isExpanded}
          >
            {isExpanded ? '▼' : '▲'}
          </ExpandButton>
          <ClearButton onClick={onClearSelection}>
            ✕ Clear Selection
          </ClearButton>
        </PanelControls>
      </PanelHeader>

      {isExpanded && (
        <PanelContent>
          <ActionCategories>
            {['data', 'organize', 'security', 'sync', 'dangerous'].map(category => {
              const categoryActions = bulkActions.filter(a => a.category === category);
              if (categoryActions.length === 0) return null;

              return (
                <ActionCategory key={category}>
                  <CategoryHeader>
                    <CategoryTitle>{formatCategoryName(category)}</CategoryTitle>
                  </CategoryHeader>
                  <CategoryActions>
                    {categoryActions.map(action => (
                      <BulkActionButton
                        key={action.id}
                        action={action}
                        disabled={!!operationInProgress}
                        isActive={operationInProgress?.id === action.id}
                        onClick={() => handleBulkAction(action)}
                      />
                    ))}
                  </CategoryActions>
                </ActionCategory>
              );
            })}
          </ActionCategories>

          {operationProgress && (
            <OperationProgressBar
              progress={operationProgress}
              action={operationInProgress!}
            />
          )}
        </PanelContent>
      )}
    </BulkPanel>
  );
};
```

## 5. Performance Optimization for Large Datasets

### 5.1 Virtual Scrolling and Pagination

#### Optimized Rendering Strategy
```typescript
class LargeDatasetRenderer {
  private visibleRange = { start: 0, end: 100 };
  private bufferSize = 20;
  private chunkSize = 100;

  // Implement windowing for 500+ accounts
  calculateVisibleItems(
    scrollTop: number,
    containerHeight: number,
    itemHeight: number
  ): { start: number; end: number } {
    const startIndex = Math.floor(scrollTop / itemHeight);
    const endIndex = Math.min(
      startIndex + Math.ceil(containerHeight / itemHeight),
      this.totalItems - 1
    );

    // Add buffer for smooth scrolling
    const bufferedStart = Math.max(0, startIndex - this.bufferSize);
    const bufferedEnd = Math.min(this.totalItems - 1, endIndex + this.bufferSize);

    return { start: bufferedStart, end: bufferedEnd };
  }

  // Implement progressive loading
  async loadDataChunk(chunkIndex: number): Promise<TelegramAccount[]> {
    const start = chunkIndex * this.chunkSize;
    const end = Math.min(start + this.chunkSize, this.totalItems);

    // Simulate database query with pagination
    return this.dataProvider.getAccounts({
      offset: start,
      limit: end - start,
      include: ['basic', 'activity', 'security'] // Only load needed fields
    });
  }

  // Memory management for large datasets
  private readonly maxCachedChunks = 10;
  private cachedChunks = new Map<number, TelegramAccount[]>();

  getCachedChunk(chunkIndex: number): TelegramAccount[] | null {
    return this.cachedChunks.get(chunkIndex) || null;
  }

  setCachedChunk(chunkIndex: number, data: TelegramAccount[]): void {
    if (this.cachedChunks.size >= this.maxCachedChunks) {
      // Remove oldest chunk
      const oldestChunk = this.cachedChunks.keys().next().value;
      this.cachedChunks.delete(oldestChunk);
    }

    this.cachedChunks.set(chunkIndex, data);
  }
}
```

### 5.2 Search Index Optimization

#### High-Performance Search Implementation
```typescript
class OptimizedSearchIndex {
  private indices = new Map<string, SearchFieldIndex>();
  private invertedIndex = new Map<string, Set<string>>();

  // Build optimized indices for fast searching
  async buildIndices(accounts: TelegramAccount[]): Promise<void> {
    const startTime = performance.now();

    // Build field-specific indices
    await Promise.all([
      this.buildUsernameIndex(accounts),
      this.buildDisplayNameIndex(accounts),
      this.buildPhoneIndex(accounts),
      this.buildTagsIndex(accounts),
      this.buildFullTextIndex(accounts)
    ]);

    const buildTime = performance.now() - startTime;
    console.log(`Search indices built in ${buildTime}ms for ${accounts.length} accounts`);
  }

  private async buildUsernameIndex(accounts: TelegramAccount[]): Promise<void> {
    const index = new SearchFieldIndex('username');

    accounts.forEach(account => {
      const username = account.username.toLowerCase();

      // Add exact match
      index.addExact(username, account.id);

      // Add prefix matches
      for (let i = 1; i <= username.length; i++) {
        index.addPrefix(username.substring(0, i), account.id);
      }

      // Add character n-grams for fuzzy matching
      const trigrams = this.generateTrigrams(username);
      trigrams.forEach(trigram => {
        index.addTrigram(trigram, account.id);
      });
    });

    this.indices.set('username', index);
  }

  // Fuzzy search with Levenshtein distance
  fuzzySearch(query: string, field: string, threshold: number = 0.8): string[] {
    const index = this.indices.get(field);
    if (!index) return [];

    const results: Array<{ id: string; score: number }> = [];

    index.getAllTerms().forEach(term => {
      const distance = this.levenshteinDistance(query, term);
      const maxDistance = Math.floor(query.length * (1 - threshold));

      if (distance <= maxDistance) {
        const score = 1 - (distance / query.length);
        const accountIds = index.getExact(term);

        accountIds.forEach(id => {
          results.push({ id, score });
        });
      }
    });

    // Sort by score and remove duplicates
    return results
      .sort((a, b) => b.score - a.score)
      .reduce((unique, item) => {
        if (!unique.some(u => u.id === item.id)) {
          unique.push(item);
        }
        return unique;
      }, [] as Array<{ id: string; score: number }>)
      .map(item => item.id);
  }

  private generateTrigrams(text: string): string[] {
    const trigrams: string[] = [];
    const paddedText = `  ${text}  `;

    for (let i = 0; i < paddedText.length - 2; i++) {
      trigrams.push(paddedText.substring(i, i + 3));
    }

    return trigrams;
  }

  private levenshteinDistance(str1: string, str2: string): number {
    const matrix = Array(str2.length + 1).fill(null).map(() => Array(str1.length + 1).fill(null));

    for (let i = 0; i <= str1.length; i++) {
      matrix[0][i] = i;
    }

    for (let j = 0; j <= str2.length; j++) {
      matrix[j][0] = j;
    }

    for (let j = 1; j <= str2.length; j++) {
      for (let i = 1; i <= str1.length; i++) {
        const indicator = str1[i - 1] === str2[j - 1] ? 0 : 1;
        matrix[j][i] = Math.min(
          matrix[j][i - 1] + 1,
          matrix[j - 1][i] + 1,
          matrix[j - 1][i - 1] + indicator
        );
      }
    }

    return matrix[str2.length][str1.length];
  }
}
```

## 6. Mobile-Specific Navigation Optimizations

### 6.1 Gesture-Based Navigation

#### Android Implementation (Kotlin)
```kotlin
class MobileNavigationOptimizer {

    @Composable
    fun GestureOptimizedAccountList(
        accounts: List<TelegramAccount>,
        onAccountSelect: (String) -> Unit,
        onQuickSwitch: (String) -> Unit,
        onBulkSelect: (List<String>) -> Unit
    ) {
        var selectedAccounts by remember { mutableStateOf(emptySet<String>()) }
        var isMultiSelectMode by remember { mutableStateOf(false) }

        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .pointerInput(Unit) {
                    detectTransformGestures { _, _, zoom, _ ->
                        if (zoom > 1.2f) {
                            // Pinch out to enter multi-select mode
                            isMultiSelectMode = true
                        } else if (zoom < 0.8f) {
                            // Pinch in to exit multi-select mode
                            isMultiSelectMode = false
                            selectedAccounts = emptySet()
                        }
                    }
                }
        ) {
            items(accounts) { account ->
                SwipeToActionCard(
                    account = account,
                    isMultiSelectMode = isMultiSelectMode,
                    isSelected = selectedAccounts.contains(account.id),
                    onSelect = {
                        if (isMultiSelectMode) {
                            selectedAccounts = if (selectedAccounts.contains(account.id)) {
                                selectedAccounts - account.id
                            } else {
                                selectedAccounts + account.id
                            }
                        } else {
                            onAccountSelect(account.id)
                        }
                    },
                    onQuickSwitch = { onQuickSwitch(account.id) },
                    onLongPress = {
                        // Long press to enter multi-select with this item
                        isMultiSelectMode = true
                        selectedAccounts = setOf(account.id)
                    }
                )
            }
        }

        // Floating action button for multi-select operations
        if (isMultiSelectMode && selectedAccounts.isNotEmpty()) {
            BulkActionsFAB(
                selectedCount = selectedAccounts.size,
                onBulkAction = { action ->
                    onBulkSelect(selectedAccounts.toList())
                }
            )
        }
    }

    @Composable
    fun SwipeToActionCard(
        account: TelegramAccount,
        isMultiSelectMode: Boolean,
        isSelected: Boolean,
        onSelect: () -> Unit,
        onQuickSwitch: () -> Unit,
        onLongPress: () -> Unit
    ) {
        val swipeableState = rememberSwipeableState(initialValue = 0)
        val anchors = mapOf(
            -300f to -1, // Left swipe (archive/delete)
            0f to 0,     // Center (default)
            300f to 1    // Right swipe (favorite/switch)
        )

        Box(
            modifier = Modifier
                .fillMaxWidth()
                .swipeable(
                    state = swipeableState,
                    anchors = anchors,
                    thresholds = { _, _ -> FractionalThreshold(0.3f) },
                    orientation = Orientation.Horizontal
                )
                .background(getSwipeBackgroundColor(swipeableState.offset.value))
        ) {
            // Background actions based on swipe direction
            SwipeActionBackground(
                swipeValue = swipeableState.offset.value,
                onLeftAction = { /* Archive/Delete */ },
                onRightAction = { /* Favorite/Quick Switch */ }
            )

            // Main card content
            Card(
                modifier = Modifier
                    .offset(x = swipeableState.offset.value.dp)
                    .combinedClickable(
                        onClick = onSelect,
                        onLongClick = onLongPress,
                        onDoubleClick = onQuickSwitch
                    ),
                elevation = CardDefaults.cardElevation(
                    defaultElevation = if (isSelected) 8.dp else 2.dp
                )
            ) {
                AccountCardContent(
                    account = account,
                    isMultiSelectMode = isMultiSelectMode,
                    isSelected = isSelected
                )
            }
        }

        // Handle swipe completion
        LaunchedEffect(swipeableState.currentValue) {
            when (swipeableState.currentValue) {
                -1 -> {
                    // Left swipe action
                    handleLeftSwipeAction(account)
                    swipeableState.snapTo(0)
                }
                1 -> {
                    // Right swipe action
                    handleRightSwipeAction(account)
                    swipeableState.snapTo(0)
                }
            }
        }
    }
}
```

### 6.2 Touch-Optimized Interface Elements

#### Responsive Touch Targets
```kotlin
@Composable
fun TouchOptimizedAccountCard(
    account: TelegramAccount,
    modifier: Modifier = Modifier
) {
    val minTouchTarget = 48.dp // Material Design minimum
    val comfortableTouchTarget = 56.dp // Comfortable size

    Card(
        modifier = modifier
            .fillMaxWidth()
            .heightIn(min = comfortableTouchTarget)
            .padding(horizontal = 16.dp, vertical = 4.dp),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            // Account info with adequate spacing
            Row(
                modifier = Modifier.weight(1f),
                verticalAlignment = Alignment.CenterVertically
            ) {
                // Avatar with status indicator
                Box {
                    AsyncImage(
                        model = account.avatarUrl,
                        contentDescription = "Avatar",
                        modifier = Modifier
                            .size(40.dp)
                            .clip(CircleShape),
                        placeholder = painterResource(R.drawable.ic_account_placeholder)
                    )

                    // Status dot
                    Box(
                        modifier = Modifier
                            .size(12.dp)
                            .clip(CircleShape)
                            .background(getStatusColor(account.status))
                            .align(Alignment.BottomEnd)
                    )
                }

                Spacer(modifier = Modifier.width(12.dp))

                // Account details
                Column {
                    Text(
                        text = "@${account.username}",
                        style = MaterialTheme.typography.titleMedium,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )

                    Text(
                        text = account.displayName,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }

            // Action buttons with adequate touch targets
            Row(
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                // Unread indicator
                if (account.unreadCount > 0) {
                    Badge(
                        modifier = Modifier.padding(4.dp)
                    ) {
                        Text(
                            text = account.unreadCount.toString(),
                            style = MaterialTheme.typography.labelSmall
                        )
                    }
                }

                // Quick switch button
                IconButton(
                    onClick = { /* Quick switch */ },
                    modifier = Modifier.size(comfortableTouchTarget)
                ) {
                    Icon(
                        imageVector = Icons.Default.SwapHoriz,
                        contentDescription = "Quick switch",
                        tint = MaterialTheme.colorScheme.primary
                    )
                }

                // More options button
                IconButton(
                    onClick = { /* Show options */ },
                    modifier = Modifier.size(comfortableTouchTarget)
                ) {
                    Icon(
                        imageVector = Icons.Default.MoreVert,
                        contentDescription = "More options"
                    )
                }
            }
        }
    }
}
```

This comprehensive 500-session organization and navigation design provides scalable, efficient, and intuitive management of large Telegram account collections across desktop and mobile platforms, ensuring users can effectively organize, search, and operate on hundreds of accounts with optimal performance and user experience.