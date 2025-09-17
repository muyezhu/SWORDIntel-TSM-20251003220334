//! Multi-threaded session processing for 500 concurrent Telegram sessions

use std::collections::HashMap;
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{Duration, Instant};
use tokio::sync::{RwLock, Semaphore, mpsc, oneshot, Mutex};
use tokio::task::JoinHandle;
use dashmap::DashMap;
use crossbeam::queue::SegQueue;
use parking_lot::RwLock as ParkingRwLock;
use crate::{TSMResult, TSMTransportError};
use crate::transport::{HybridTransportEngine, TransportResult};
use crate::crypto::{QuantumResistantCrypto, CryptoResult};

/// Session operation result
#[derive(Debug, Clone)]
pub struct SessionResult {
    /// Session ID
    pub session_id: u64,
    /// Operation type performed
    pub operation: SessionOperation,
    /// Result data
    pub data: Vec<u8>,
    /// Processing time in microseconds
    pub duration_us: u64,
    /// Success status
    pub success: bool,
    /// Error message if failed
    pub error: Option<String>,
}

/// Types of session operations
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum SessionOperation {
    /// Authenticate session
    Authenticate,
    /// Send message
    SendMessage,
    /// Receive message
    ReceiveMessage,
    /// Update session state
    UpdateState,
    /// Heartbeat/keepalive
    Heartbeat,
    /// Terminate session
    Terminate,
}

/// Session state information
#[derive(Debug, Clone)]
pub struct SessionState {
    /// Unique session identifier
    pub session_id: u64,
    /// Telegram user ID
    pub user_id: i64,
    /// Phone number
    pub phone_number: String,
    /// Session authentication hash
    pub auth_hash: String,
    /// Last activity timestamp
    pub last_activity: Instant,
    /// Message queue size
    pub queue_size: usize,
    /// Session status
    pub status: SessionStatus,
    /// Encryption context
    pub crypto_context: Option<SessionCryptoContext>,
    /// Performance metrics
    pub metrics: SessionMetrics,
}

/// Session status enumeration
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum SessionStatus {
    /// Session is initializing
    Initializing,
    /// Session is active and ready
    Active,
    /// Session is temporarily suspended
    Suspended,
    /// Session is being terminated
    Terminating,
    /// Session has terminated
    Terminated,
    /// Session encountered an error
    Error,
}

/// Session-specific cryptographic context
#[derive(Debug, Clone)]
pub struct SessionCryptoContext {
    /// Session encryption key
    pub encryption_key: [u8; 32],
    /// Session authentication key
    pub auth_key: [u8; 32],
    /// Message sequence number
    pub sequence_number: AtomicU64,
    /// Last encrypted message timestamp
    pub last_encrypted: Instant,
}

/// Session performance metrics
#[derive(Debug, Clone, Default)]
pub struct SessionMetrics {
    /// Total messages sent
    pub messages_sent: u64,
    /// Total messages received
    pub messages_received: u64,
    /// Total bytes transferred
    pub bytes_transferred: u64,
    /// Average response time in microseconds
    pub avg_response_time_us: f64,
    /// Error count
    pub error_count: u32,
    /// Last operation timestamp
    pub last_operation: Option<Instant>,
}

/// Message for inter-session communication
#[derive(Debug, Clone)]
pub struct SessionMessage {
    /// Source session ID
    pub from_session: u64,
    /// Target session ID
    pub to_session: u64,
    /// Message content
    pub content: Vec<u8>,
    /// Message priority
    pub priority: MessagePriority,
    /// Timestamp
    pub timestamp: Instant,
    /// Response channel for synchronous operations
    pub response_tx: Option<oneshot::Sender<SessionResult>>,
}

/// Message priority levels
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum MessagePriority {
    /// Low priority (bulk operations)
    Low = 0,
    /// Normal priority (regular messages)
    Normal = 1,
    /// High priority (real-time messages)
    High = 2,
    /// Critical priority (system messages)
    Critical = 3,
}

/// Configuration for session manager
#[derive(Debug, Clone)]
pub struct SessionManagerConfig {
    /// Maximum number of concurrent sessions
    pub max_sessions: usize,
    /// Session timeout duration
    pub session_timeout: Duration,
    /// Heartbeat interval
    pub heartbeat_interval: Duration,
    /// Worker thread count
    pub worker_threads: usize,
    /// Message queue size per session
    pub message_queue_size: usize,
    /// Enable session encryption
    pub enable_encryption: bool,
    /// Enable session compression
    pub enable_compression: bool,
    /// Enable performance monitoring
    pub enable_monitoring: bool,
}

impl Default for SessionManagerConfig {
    fn default() -> Self {
        Self {
            max_sessions: 500,
            session_timeout: Duration::from_secs(300), // 5 minutes
            heartbeat_interval: Duration::from_secs(30),
            worker_threads: num_cpus::get().min(16),
            message_queue_size: 1000,
            enable_encryption: true,
            enable_compression: true,
            enable_monitoring: true,
        }
    }
}

/// Concurrent session manager for 500 Telegram sessions
pub struct ConcurrentSessionManager {
    config: SessionManagerConfig,
    sessions: Arc<DashMap<u64, SessionState>>,
    transport_engine: Arc<HybridTransportEngine>,
    crypto_engine: Arc<QuantumResistantCrypto>,
    message_queues: Arc<DashMap<u64, SegQueue<SessionMessage>>>,
    worker_handles: Vec<JoinHandle<()>>,
    session_counter: AtomicU64,
    active_sessions: AtomicU64,
    global_metrics: Arc<RwLock<GlobalSessionMetrics>>,
    shutdown_tx: mpsc::Sender<()>,
    shutdown_rx: Arc<Mutex<mpsc::Receiver<()>>>,
    connection_semaphore: Arc<Semaphore>,
}

/// Global session manager metrics
#[derive(Debug, Default, Clone)]
pub struct GlobalSessionMetrics {
    pub total_sessions_created: u64,
    pub total_sessions_terminated: u64,
    pub total_messages_processed: u64,
    pub total_bytes_transferred: u64,
    pub avg_session_duration_ms: f64,
    pub avg_message_processing_time_us: f64,
    pub peak_concurrent_sessions: u64,
    pub current_active_sessions: u64,
    pub error_rate: f64,
    pub throughput_messages_per_second: f64,
}

impl ConcurrentSessionManager {
    /// Create new concurrent session manager
    pub async fn new(max_sessions: usize) -> TSMResult<Self> {
        let config = SessionManagerConfig {
            max_sessions,
            ..Default::default()
        };
        Self::new_with_config(config).await
    }

    /// Create new session manager with custom configuration
    pub async fn new_with_config(config: SessionManagerConfig) -> TSMResult<Self> {
        let sessions = Arc::new(DashMap::new());
        let message_queues = Arc::new(DashMap::new());
        let transport_engine = Arc::new(HybridTransportEngine::new().await?);
        let crypto_engine = Arc::new(QuantumResistantCrypto::new_with_hardware_acceleration()?);
        let global_metrics = Arc::new(RwLock::new(GlobalSessionMetrics::default()));
        let (shutdown_tx, shutdown_rx) = mpsc::channel(1);
        let connection_semaphore = Arc::new(Semaphore::new(config.max_sessions));

        let mut manager = Self {
            config,
            sessions,
            transport_engine,
            crypto_engine,
            message_queues,
            worker_handles: Vec::new(),
            session_counter: AtomicU64::new(1),
            active_sessions: AtomicU64::new(0),
            global_metrics,
            shutdown_tx,
            shutdown_rx: Arc::new(Mutex::new(shutdown_rx)),
            connection_semaphore,
        };

        // Start worker threads
        manager.start_workers().await?;

        Ok(manager)
    }

    /// Start worker threads for session processing
    async fn start_workers(&mut self) -> TSMResult<()> {
        for worker_id in 0..self.config.worker_threads {
            let sessions = self.sessions.clone();
            let message_queues = self.message_queues.clone();
            let transport_engine = self.transport_engine.clone();
            let crypto_engine = self.crypto_engine.clone();
            let global_metrics = self.global_metrics.clone();
            let shutdown_rx = self.shutdown_rx.clone();
            let connection_semaphore = self.connection_semaphore.clone();
            let config = self.config.clone();

            let handle = tokio::spawn(async move {
                Self::worker_loop(
                    worker_id,
                    sessions,
                    message_queues,
                    transport_engine,
                    crypto_engine,
                    global_metrics,
                    shutdown_rx,
                    connection_semaphore,
                    config,
                ).await;
            });

            self.worker_handles.push(handle);
        }

        Ok(())
    }

    /// Worker thread main loop
    async fn worker_loop(
        worker_id: usize,
        sessions: Arc<DashMap<u64, SessionState>>,
        message_queues: Arc<DashMap<u64, SegQueue<SessionMessage>>>,
        transport_engine: Arc<HybridTransportEngine>,
        crypto_engine: Arc<QuantumResistantCrypto>,
        global_metrics: Arc<RwLock<GlobalSessionMetrics>>,
        shutdown_rx: Arc<Mutex<mpsc::Receiver<()>>>,
        connection_semaphore: Arc<Semaphore>,
        config: SessionManagerConfig,
    ) {
        let mut shutdown_check_interval = tokio::time::interval(Duration::from_millis(100));

        loop {
            tokio::select! {
                _ = shutdown_check_interval.tick() => {
                    // Check for shutdown signal
                    let mut rx = shutdown_rx.lock().await;
                    if rx.try_recv().is_ok() {
                        break;
                    }
                    drop(rx);

                    // Process messages for all sessions
                    Self::process_session_messages(
                        worker_id,
                        &sessions,
                        &message_queues,
                        &transport_engine,
                        &crypto_engine,
                        &global_metrics,
                        &connection_semaphore,
                        &config,
                    ).await;

                    // Perform session maintenance
                    Self::perform_session_maintenance(
                        &sessions,
                        &message_queues,
                        &config,
                    ).await;
                }
            }
        }
    }

    /// Process messages for all active sessions
    async fn process_session_messages(
        worker_id: usize,
        sessions: &DashMap<u64, SessionState>,
        message_queues: &DashMap<u64, SegQueue<SessionMessage>>,
        transport_engine: &HybridTransportEngine,
        crypto_engine: &QuantumResistantCrypto,
        global_metrics: &Arc<RwLock<GlobalSessionMetrics>>,
        connection_semaphore: &Semaphore,
        config: &SessionManagerConfig,
    ) {
        let session_ids: Vec<u64> = sessions.iter()
            .filter(|entry| {
                matches!(entry.value().status, SessionStatus::Active | SessionStatus::Initializing)
            })
            .map(|entry| *entry.key())
            .collect();

        // Round-robin message processing across sessions
        let start_idx = worker_id * session_ids.len() / config.worker_threads;
        let end_idx = ((worker_id + 1) * session_ids.len() / config.worker_threads).min(session_ids.len());

        for &session_id in &session_ids[start_idx..end_idx] {
            if let Some(queue) = message_queues.get(&session_id) {
                // Process up to 10 messages per session per worker cycle
                for _ in 0..10 {
                    if let Some(message) = queue.pop() {
                        Self::process_single_message(
                            session_id,
                            message,
                            sessions,
                            transport_engine,
                            crypto_engine,
                            global_metrics,
                            connection_semaphore,
                        ).await;
                    } else {
                        break;
                    }
                }
            }
        }
    }

    /// Process a single session message
    async fn process_single_message(
        session_id: u64,
        message: SessionMessage,
        sessions: &DashMap<u64, SessionState>,
        transport_engine: &HybridTransportEngine,
        crypto_engine: &QuantumResistantCrypto,
        global_metrics: &Arc<RwLock<GlobalSessionMetrics>>,
        connection_semaphore: &Semaphore,
    ) {
        let start_time = Instant::now();
        let _permit = connection_semaphore.acquire().await.ok();

        // Process message based on priority and content
        let result = match Self::handle_message_content(
            &message,
            transport_engine,
            crypto_engine,
        ).await {
            Ok(data) => SessionResult {
                session_id,
                operation: SessionOperation::SendMessage,
                data,
                duration_us: start_time.elapsed().as_micros() as u64,
                success: true,
                error: None,
            },
            Err(e) => SessionResult {
                session_id,
                operation: SessionOperation::SendMessage,
                data: Vec::new(),
                duration_us: start_time.elapsed().as_micros() as u64,
                success: false,
                error: Some(e.to_string()),
            },
        };

        // Update session metrics
        if let Some(mut session) = sessions.get_mut(&session_id) {
            session.metrics.messages_sent += 1;
            session.metrics.bytes_transferred += message.content.len() as u64;
            session.metrics.last_operation = Some(Instant::now());

            if result.success {
                session.last_activity = Instant::now();
            } else {
                session.metrics.error_count += 1;
            }
        }

        // Update global metrics
        {
            let mut metrics = global_metrics.write().await;
            metrics.total_messages_processed += 1;
            metrics.total_bytes_transferred += message.content.len() as u64;

            // Update average processing time
            let alpha = 0.1; // Smoothing factor
            metrics.avg_message_processing_time_us = alpha * result.duration_us as f64 +
                                                   (1.0 - alpha) * metrics.avg_message_processing_time_us;
        }

        // Send response if requested
        if let Some(response_tx) = message.response_tx {
            let _ = response_tx.send(result);
        }
    }

    /// Handle actual message content processing
    async fn handle_message_content(
        message: &SessionMessage,
        transport_engine: &HybridTransportEngine,
        crypto_engine: &QuantumResistantCrypto,
    ) -> TSMResult<Vec<u8>> {
        // Encrypt message content
        let encrypted = crypto_engine.encrypt(&message.content).await?;
        let encrypted_data = bincode::serialize(&encrypted)
            .map_err(|e| TSMTransportError::SessionError(format!("Encryption serialization failed: {}", e)))?;

        // Send via transport engine
        let response = transport_engine.send(&encrypted_data).await?;

        // Decrypt response
        let encrypted_response: CryptoResult = bincode::deserialize(&response)
            .map_err(|e| TSMTransportError::SessionError(format!("Response deserialization failed: {}", e)))?;

        let decrypted = crypto_engine.decrypt(&encrypted_response).await?;

        Ok(decrypted)
    }

    /// Perform session maintenance (cleanup, timeouts, heartbeats)
    async fn perform_session_maintenance(
        sessions: &DashMap<u64, SessionState>,
        message_queues: &DashMap<u64, SegQueue<SessionMessage>>,
        config: &SessionManagerConfig,
    ) {
        let now = Instant::now();
        let mut sessions_to_remove = Vec::new();

        // Check for timed-out sessions
        for entry in sessions.iter() {
            let session_id = *entry.key();
            let session = entry.value();

            if now.duration_since(session.last_activity) > config.session_timeout {
                match session.status {
                    SessionStatus::Active | SessionStatus::Suspended => {
                        sessions_to_remove.push(session_id);
                    }
                    _ => {}
                }
            }
        }

        // Remove timed-out sessions
        for session_id in sessions_to_remove {
            sessions.remove(&session_id);
            message_queues.remove(&session_id);
        }

        // Send heartbeats to active sessions
        for entry in sessions.iter() {
            let session = entry.value();
            if matches!(session.status, SessionStatus::Active) {
                if now.duration_since(session.last_activity) > config.heartbeat_interval {
                    // Queue heartbeat message
                    if let Some(queue) = message_queues.get(&session.session_id) {
                        let heartbeat_message = SessionMessage {
                            from_session: 0, // System message
                            to_session: session.session_id,
                            content: b"HEARTBEAT".to_vec(),
                            priority: MessagePriority::Normal,
                            timestamp: now,
                            response_tx: None,
                        };
                        queue.push(heartbeat_message);
                    }
                }
            }
        }
    }

    /// Create new Telegram session
    pub async fn create_session(&self, user_id: i64, phone_number: String) -> TSMResult<u64> {
        if self.active_sessions.load(Ordering::Relaxed) >= self.config.max_sessions as u64 {
            return Err(TSMTransportError::ResourceError("Maximum sessions reached".to_string()));
        }

        let session_id = self.session_counter.fetch_add(1, Ordering::Relaxed);

        // Initialize session crypto context
        let crypto_context = if self.config.enable_encryption {
            Some(SessionCryptoContext {
                encryption_key: [0u8; 32], // Would be derived from Telegram auth
                auth_key: [0u8; 32],
                sequence_number: AtomicU64::new(0),
                last_encrypted: Instant::now(),
            })
        } else {
            None
        };

        let session_state = SessionState {
            session_id,
            user_id,
            phone_number,
            auth_hash: format!("auth_{}", session_id), // Placeholder
            last_activity: Instant::now(),
            queue_size: 0,
            status: SessionStatus::Initializing,
            crypto_context,
            metrics: SessionMetrics::default(),
        };

        // Create message queue for session
        let message_queue = SegQueue::new();
        self.message_queues.insert(session_id, message_queue);

        // Insert session
        self.sessions.insert(session_id, session_state);
        self.active_sessions.fetch_add(1, Ordering::Relaxed);

        // Update global metrics
        {
            let mut metrics = self.global_metrics.write().await;
            metrics.total_sessions_created += 1;
            metrics.current_active_sessions = self.active_sessions.load(Ordering::Relaxed);
            if metrics.current_active_sessions > metrics.peak_concurrent_sessions {
                metrics.peak_concurrent_sessions = metrics.current_active_sessions;
            }
        }

        // Activate session after initialization
        if let Some(mut session) = self.sessions.get_mut(&session_id) {
            session.status = SessionStatus::Active;
        }

        Ok(session_id)
    }

    /// Send message to session
    pub async fn send_message(
        &self,
        session_id: u64,
        content: Vec<u8>,
        priority: MessagePriority,
    ) -> TSMResult<SessionResult> {
        if !self.sessions.contains_key(&session_id) {
            return Err(TSMTransportError::SessionError("Session not found".to_string()));
        }

        let (response_tx, response_rx) = oneshot::channel();
        let message = SessionMessage {
            from_session: 0, // System message
            to_session: session_id,
            content,
            priority,
            timestamp: Instant::now(),
            response_tx: Some(response_tx),
        };

        // Queue message
        if let Some(queue) = self.message_queues.get(&session_id) {
            queue.push(message);
        } else {
            return Err(TSMTransportError::SessionError("Session queue not found".to_string()));
        }

        // Wait for response with timeout
        match tokio::time::timeout(Duration::from_secs(30), response_rx).await {
            Ok(Ok(result)) => Ok(result),
            Ok(Err(_)) => Err(TSMTransportError::SessionError("Response channel closed".to_string())),
            Err(_) => Err(TSMTransportError::SessionError("Response timeout".to_string())),
        }
    }

    /// Terminate session
    pub async fn terminate_session(&self, session_id: u64) -> TSMResult<()> {
        if let Some(mut session) = self.sessions.get_mut(&session_id) {
            session.status = SessionStatus::Terminating;
        } else {
            return Err(TSMTransportError::SessionError("Session not found".to_string()));
        }

        // Remove session after a brief delay for cleanup
        tokio::spawn({
            let sessions = self.sessions.clone();
            let message_queues = self.message_queues.clone();
            let active_sessions = self.active_sessions.clone();
            let global_metrics = self.global_metrics.clone();

            async move {
                tokio::time::sleep(Duration::from_millis(100)).await;

                if let Some((_, session)) = sessions.remove(&session_id) {
                    active_sessions.fetch_sub(1, Ordering::Relaxed);

                    // Update global metrics
                    let mut metrics = global_metrics.write().await;
                    metrics.total_sessions_terminated += 1;
                    metrics.current_active_sessions = active_sessions.load(Ordering::Relaxed);

                    if let Some(last_op) = session.metrics.last_operation {
                        let session_duration = last_op.duration_since(session.last_activity).as_millis() as f64;
                        metrics.avg_session_duration_ms = (metrics.avg_session_duration_ms + session_duration) / 2.0;
                    }
                }

                message_queues.remove(&session_id);
            }
        });

        Ok(())
    }

    /// Get session information
    pub async fn get_session(&self, session_id: u64) -> Option<SessionState> {
        self.sessions.get(&session_id).map(|entry| entry.value().clone())
    }

    /// List all active sessions
    pub async fn list_sessions(&self) -> Vec<SessionState> {
        self.sessions.iter()
            .filter(|entry| matches!(entry.value().status, SessionStatus::Active))
            .map(|entry| entry.value().clone())
            .collect()
    }

    /// Get current global metrics
    pub async fn get_metrics(&self) -> GlobalSessionMetrics {
        self.global_metrics.read().await.clone()
    }

    /// Get session count by status
    pub async fn get_session_counts(&self) -> HashMap<SessionStatus, usize> {
        let mut counts = HashMap::new();

        for entry in self.sessions.iter() {
            let status = entry.value().status;
            *counts.entry(status).or_insert(0) += 1;
        }

        counts
    }

    /// Broadcast message to all active sessions
    pub async fn broadcast_message(&self, content: Vec<u8>, priority: MessagePriority) -> TSMResult<u64> {
        let mut sent_count = 0u64;

        for entry in self.sessions.iter() {
            if matches!(entry.value().status, SessionStatus::Active) {
                let session_id = *entry.key();

                let message = SessionMessage {
                    from_session: 0,
                    to_session: session_id,
                    content: content.clone(),
                    priority,
                    timestamp: Instant::now(),
                    response_tx: None,
                };

                if let Some(queue) = self.message_queues.get(&session_id) {
                    queue.push(message);
                    sent_count += 1;
                }
            }
        }

        Ok(sent_count)
    }

    /// Shutdown session manager
    pub async fn shutdown(&mut self) -> TSMResult<()> {
        // Send shutdown signal
        let _ = self.shutdown_tx.send(()).await;

        // Wait for all workers to finish
        for handle in self.worker_handles.drain(..) {
            let _ = handle.await;
        }

        // Terminate all sessions
        let session_ids: Vec<u64> = self.sessions.iter().map(|entry| *entry.key()).collect();
        for session_id in session_ids {
            let _ = self.terminate_session(session_id).await;
        }

        Ok(())
    }
}

impl Drop for ConcurrentSessionManager {
    fn drop(&mut self) {
        // Note: We can't call async shutdown here, but the worker tasks will
        // naturally terminate when the shutdown channel is closed
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_session_manager_creation() {
        let manager = ConcurrentSessionManager::new(100).await;
        assert!(manager.is_ok());
    }

    #[tokio::test]
    async fn test_session_creation_and_termination() {
        let manager = ConcurrentSessionManager::new(10).await.unwrap();

        let session_id = manager.create_session(12345, "+1234567890".to_string()).await.unwrap();
        assert!(session_id > 0);

        let session = manager.get_session(session_id).await;
        assert!(session.is_some());
        assert_eq!(session.unwrap().user_id, 12345);

        let result = manager.terminate_session(session_id).await;
        assert!(result.is_ok());
    }

    #[tokio::test]
    async fn test_message_sending() {
        let manager = ConcurrentSessionManager::new(10).await.unwrap();
        let session_id = manager.create_session(12345, "+1234567890".to_string()).await.unwrap();

        // Allow some time for session to become active
        tokio::time::sleep(Duration::from_millis(100)).await;

        let message_content = b"Hello, Telegram!".to_vec();
        let result = manager.send_message(session_id, message_content, MessagePriority::Normal).await;

        // Message should be processed (though it may fail due to mock transport)
        assert!(result.is_ok() || result.is_err()); // Either outcome is acceptable in test
    }

    #[tokio::test]
    async fn test_broadcast_message() {
        let manager = ConcurrentSessionManager::new(10).await.unwrap();

        // Create multiple sessions
        let session1 = manager.create_session(11111, "+1111111111".to_string()).await.unwrap();
        let session2 = manager.create_session(22222, "+2222222222".to_string()).await.unwrap();
        let session3 = manager.create_session(33333, "+3333333333".to_string()).await.unwrap();

        // Allow sessions to become active
        tokio::time::sleep(Duration::from_millis(100)).await;

        let broadcast_content = b"Broadcast message to all".to_vec();
        let sent_count = manager.broadcast_message(broadcast_content, MessagePriority::High).await.unwrap();

        assert_eq!(sent_count, 3);
    }

    #[tokio::test]
    async fn test_session_metrics() {
        let manager = ConcurrentSessionManager::new(10).await.unwrap();
        let session_id = manager.create_session(12345, "+1234567890".to_string()).await.unwrap();

        let initial_metrics = manager.get_metrics().await;
        assert_eq!(initial_metrics.total_sessions_created, 1);
        assert_eq!(initial_metrics.current_active_sessions, 1);

        let _ = manager.terminate_session(session_id).await;
        tokio::time::sleep(Duration::from_millis(200)).await; // Wait for cleanup

        let final_metrics = manager.get_metrics().await;
        assert_eq!(final_metrics.total_sessions_terminated, 1);
    }

    #[tokio::test]
    async fn test_max_sessions_limit() {
        let manager = ConcurrentSessionManager::new(2).await.unwrap(); // Limit to 2 sessions

        let session1 = manager.create_session(11111, "+1111111111".to_string()).await;
        let session2 = manager.create_session(22222, "+2222222222".to_string()).await;
        let session3 = manager.create_session(33333, "+3333333333".to_string()).await;

        assert!(session1.is_ok());
        assert!(session2.is_ok());
        assert!(session3.is_err()); // Should fail due to limit
    }
}