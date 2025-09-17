//! Rust-based monitoring and metrics collection for transport operations

use std::collections::{HashMap, VecDeque};
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, AtomicBool, Ordering};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use tokio::sync::RwLock;
use tokio::time::interval;
use serde::{Serialize, Deserialize};
use metrics::{Key, Recorder, Unit};
use tracing::{info, warn, error, debug};
use crate::{TSMResult, TSMTransportError};

/// Performance monitor for transport operations
pub struct PerformanceMonitor {
    metrics: Arc<RwLock<TransportMetrics>>,
    operation_history: Arc<RwLock<VecDeque<OperationRecord>>>,
    system_stats: Arc<RwLock<SystemStats>>,
    is_recording: AtomicBool,
    start_time: Instant,
    config: MonitoringConfig,
}

/// Configuration for performance monitoring
#[derive(Debug, Clone)]
pub struct MonitoringConfig {
    /// Maximum number of operation records to keep
    pub max_history_size: usize,
    /// Metrics collection interval
    pub collection_interval: Duration,
    /// Enable detailed operation tracking
    pub enable_detailed_tracking: bool,
    /// Enable system resource monitoring
    pub enable_system_monitoring: bool,
    /// Enable performance alerting
    pub enable_alerting: bool,
    /// Performance thresholds for alerting
    pub thresholds: PerformanceThresholds,
}

/// Performance thresholds for alerting
#[derive(Debug, Clone)]
pub struct PerformanceThresholds {
    /// Maximum acceptable latency in microseconds
    pub max_latency_us: u64,
    /// Maximum acceptable error rate (0.0-1.0)
    pub max_error_rate: f64,
    /// Minimum acceptable throughput in operations per second
    pub min_throughput_ops: f64,
    /// Maximum acceptable memory usage in bytes
    pub max_memory_bytes: u64,
    /// Maximum acceptable CPU usage percentage (0.0-100.0)
    pub max_cpu_percent: f64,
}

impl Default for MonitoringConfig {
    fn default() -> Self {
        Self {
            max_history_size: 10000,
            collection_interval: Duration::from_secs(1),
            enable_detailed_tracking: true,
            enable_system_monitoring: true,
            enable_alerting: true,
            thresholds: PerformanceThresholds {
                max_latency_us: 10_000_000, // 10 seconds
                max_error_rate: 0.05,       // 5%
                min_throughput_ops: 100.0,  // 100 ops/sec
                max_memory_bytes: 1024 * 1024 * 1024, // 1GB
                max_cpu_percent: 80.0,      // 80%
            },
        }
    }
}

/// Comprehensive transport metrics
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct TransportMetrics {
    // Operation counters
    pub total_operations: u64,
    pub successful_operations: u64,
    pub failed_operations: u64,

    // Timing metrics
    pub total_duration_us: u64,
    pub min_duration_us: u64,
    pub max_duration_us: u64,
    pub avg_duration_us: f64,
    pub p50_duration_us: u64,
    pub p95_duration_us: u64,
    pub p99_duration_us: u64,

    // Throughput metrics
    pub operations_per_second: f64,
    pub bytes_per_second: f64,
    pub requests_per_minute: f64,

    // Data transfer metrics
    pub total_bytes_transferred: u64,
    pub total_bytes_received: u64,
    pub total_bytes_sent: u64,

    // Error metrics
    pub error_rate: f64,
    pub timeout_count: u64,
    pub connection_errors: u64,
    pub authentication_errors: u64,

    // Resource utilization
    pub memory_usage_bytes: u64,
    pub cpu_usage_percent: f64,
    pub network_usage_bps: f64,
    pub disk_io_bps: f64,

    // Component-specific metrics
    pub compression_metrics: CompressionMetrics,
    pub crypto_metrics: CryptoMetrics,
    pub transport_metrics: TransportComponentMetrics,
    pub session_metrics: SessionMetrics,

    // Time tracking
    pub last_updated: u64, // Unix timestamp
    pub uptime_seconds: u64,
}

/// Compression component metrics
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct CompressionMetrics {
    pub total_compressions: u64,
    pub total_decompressions: u64,
    pub total_bytes_in: u64,
    pub total_bytes_out: u64,
    pub avg_compression_ratio: f64,
    pub avg_compression_time_us: f64,
    pub compression_errors: u64,
}

/// Cryptography component metrics
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct CryptoMetrics {
    pub total_encryptions: u64,
    pub total_decryptions: u64,
    pub total_signatures: u64,
    pub total_verifications: u64,
    pub avg_encryption_time_us: f64,
    pub avg_decryption_time_us: f64,
    pub crypto_errors: u64,
}

/// Transport component metrics
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct TransportComponentMetrics {
    pub dns_requests: u64,
    pub https_requests: u64,
    pub websocket_connections: u64,
    pub grpc_calls: u64,
    pub transport_errors: u64,
    pub avg_transport_latency_us: f64,
}

/// Session management metrics
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct SessionMetrics {
    pub active_sessions: u64,
    pub total_sessions_created: u64,
    pub total_sessions_terminated: u64,
    pub avg_session_duration_ms: f64,
    pub session_errors: u64,
}

/// Individual operation record for detailed tracking
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OperationRecord {
    pub timestamp: u64,
    pub operation_type: String,
    pub duration_us: u64,
    pub bytes_processed: u64,
    pub success: bool,
    pub error_message: Option<String>,
    pub component: String,
    pub session_id: Option<u64>,
}

/// System resource statistics
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct SystemStats {
    pub cpu_usage_percent: f64,
    pub memory_usage_bytes: u64,
    pub memory_total_bytes: u64,
    pub disk_read_bps: f64,
    pub disk_write_bps: f64,
    pub network_rx_bps: f64,
    pub network_tx_bps: f64,
    pub load_average: [f64; 3], // 1min, 5min, 15min
    pub uptime_seconds: u64,
}

/// Performance alert notification
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PerformanceAlert {
    pub timestamp: u64,
    pub alert_type: AlertType,
    pub severity: AlertSeverity,
    pub metric_name: String,
    pub current_value: f64,
    pub threshold_value: f64,
    pub message: String,
}

/// Types of performance alerts
#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum AlertType {
    HighLatency,
    HighErrorRate,
    LowThroughput,
    HighMemoryUsage,
    HighCpuUsage,
    ConnectionFailure,
    SystemError,
}

/// Alert severity levels
#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum AlertSeverity {
    Info,
    Warning,
    Critical,
    Emergency,
}

/// Performance guard for automatic operation tracking
pub struct PerformanceGuard {
    monitor: Arc<PerformanceMonitor>,
    operation_type: String,
    component: String,
    start_time: Instant,
    bytes_processed: AtomicU64,
    session_id: Option<u64>,
}

impl PerformanceMonitor {
    /// Create new performance monitor
    pub fn new() -> TSMResult<Self> {
        Self::new_with_config(MonitoringConfig::default())
    }

    /// Create new performance monitor with custom configuration
    pub fn new_with_config(config: MonitoringConfig) -> TSMResult<Self> {
        let metrics = Arc::new(RwLock::new(TransportMetrics::default()));
        let operation_history = Arc::new(RwLock::new(VecDeque::with_capacity(config.max_history_size)));
        let system_stats = Arc::new(RwLock::new(SystemStats::default()));

        let monitor = Self {
            metrics,
            operation_history,
            system_stats,
            is_recording: AtomicBool::new(true),
            start_time: Instant::now(),
            config,
        };

        // Start background monitoring tasks
        monitor.start_background_monitoring();

        Ok(monitor)
    }

    /// Start background monitoring tasks
    fn start_background_monitoring(&self) {
        let metrics = self.metrics.clone();
        let system_stats = self.system_stats.clone();
        let config = self.config.clone();

        // System metrics collection task
        if config.enable_system_monitoring {
            tokio::spawn(async move {
                let mut interval = interval(config.collection_interval);
                loop {
                    interval.tick().await;
                    if let Err(e) = Self::collect_system_metrics(&system_stats).await {
                        warn!("Failed to collect system metrics: {}", e);
                    }
                }
            });
        }

        // Metrics aggregation task
        let metrics_clone = self.metrics.clone();
        let operation_history = self.operation_history.clone();
        tokio::spawn(async move {
            let mut interval = interval(Duration::from_secs(5));
            loop {
                interval.tick().await;
                if let Err(e) = Self::aggregate_metrics(&metrics_clone, &operation_history).await {
                    warn!("Failed to aggregate metrics: {}", e);
                }
            }
        });

        // Performance alerting task
        if config.enable_alerting {
            let metrics_clone = self.metrics.clone();
            let thresholds = config.thresholds.clone();
            tokio::spawn(async move {
                let mut interval = interval(Duration::from_secs(10));
                loop {
                    interval.tick().await;
                    if let Err(e) = Self::check_performance_alerts(&metrics_clone, &thresholds).await {
                        warn!("Failed to check performance alerts: {}", e);
                    }
                }
            });
        }
    }

    /// Start tracking an operation
    pub fn start_operation(&self, operation_type: &str) -> PerformanceGuard {
        self.start_operation_with_component(operation_type, "unknown")
    }

    /// Start tracking an operation with component information
    pub fn start_operation_with_component(&self, operation_type: &str, component: &str) -> PerformanceGuard {
        PerformanceGuard {
            monitor: Arc::new(self.clone()),
            operation_type: operation_type.to_string(),
            component: component.to_string(),
            start_time: Instant::now(),
            bytes_processed: AtomicU64::new(0),
            session_id: None,
        }
    }

    /// Start tracking a session operation
    pub fn start_session_operation(&self, operation_type: &str, session_id: u64) -> PerformanceGuard {
        PerformanceGuard {
            monitor: Arc::new(self.clone()),
            operation_type: operation_type.to_string(),
            component: "session".to_string(),
            start_time: Instant::now(),
            bytes_processed: AtomicU64::new(0),
            session_id: Some(session_id),
        }
    }

    /// Record operation completion
    pub async fn record_operation(
        &self,
        operation_type: &str,
        component: &str,
        duration: Duration,
        bytes_processed: u64,
        success: bool,
        error_message: Option<String>,
        session_id: Option<u64>,
    ) {
        if !self.is_recording.load(Ordering::Relaxed) {
            return;
        }

        let duration_us = duration.as_micros() as u64;
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap_or_default()
            .as_secs();

        // Create operation record
        let record = OperationRecord {
            timestamp: now,
            operation_type: operation_type.to_string(),
            duration_us,
            bytes_processed,
            success,
            error_message,
            component: component.to_string(),
            session_id,
        };

        // Add to history
        if self.config.enable_detailed_tracking {
            let mut history = self.operation_history.write().await;
            if history.len() >= self.config.max_history_size {
                history.pop_front();
            }
            history.push_back(record);
        }

        // Update real-time metrics
        let mut metrics = self.metrics.write().await;
        metrics.total_operations += 1;

        if success {
            metrics.successful_operations += 1;
        } else {
            metrics.failed_operations += 1;
        }

        metrics.total_duration_us += duration_us;
        metrics.total_bytes_transferred += bytes_processed;

        // Update min/max duration
        if metrics.min_duration_us == 0 || duration_us < metrics.min_duration_us {
            metrics.min_duration_us = duration_us;
        }
        if duration_us > metrics.max_duration_us {
            metrics.max_duration_us = duration_us;
        }

        // Update average duration
        if metrics.total_operations > 0 {
            metrics.avg_duration_us = metrics.total_duration_us as f64 / metrics.total_operations as f64;
        }

        // Update error rate
        if metrics.total_operations > 0 {
            metrics.error_rate = metrics.failed_operations as f64 / metrics.total_operations as f64;
        }

        // Update last updated timestamp
        metrics.last_updated = now;
        metrics.uptime_seconds = self.start_time.elapsed().as_secs();
    }

    /// Get current metrics snapshot
    pub async fn get_metrics(&self) -> TransportMetrics {
        self.metrics.read().await.clone()
    }

    /// Get operation history
    pub async fn get_operation_history(&self) -> Vec<OperationRecord> {
        self.operation_history.read().await.iter().cloned().collect()
    }

    /// Get system statistics
    pub async fn get_system_stats(&self) -> SystemStats {
        self.system_stats.read().await.clone()
    }

    /// Export metrics in JSON format
    pub async fn export_metrics_json(&self) -> TSMResult<String> {
        let metrics = self.get_metrics().await;
        serde_json::to_string_pretty(&metrics)
            .map_err(|e| TSMTransportError::ResourceError(format!("Metrics serialization failed: {}", e)))
    }

    /// Export operation history in JSON format
    pub async fn export_history_json(&self) -> TSMResult<String> {
        let history = self.get_operation_history().await;
        serde_json::to_string_pretty(&history)
            .map_err(|e| TSMTransportError::ResourceError(format!("History serialization failed: {}", e)))
    }

    /// Reset all metrics
    pub async fn reset_metrics(&self) {
        let mut metrics = self.metrics.write().await;
        *metrics = TransportMetrics::default();

        let mut history = self.operation_history.write().await;
        history.clear();
    }

    /// Enable or disable recording
    pub fn set_recording(&self, enabled: bool) {
        self.is_recording.store(enabled, Ordering::Relaxed);
    }

    /// Collect system resource metrics
    async fn collect_system_metrics(system_stats: &Arc<RwLock<SystemStats>>) -> TSMResult<()> {
        let mut stats = system_stats.write().await;

        // Collect CPU usage (simplified - would use proper system API in production)
        stats.cpu_usage_percent = Self::get_cpu_usage().await?;

        // Collect memory usage
        let (used, total) = Self::get_memory_usage().await?;
        stats.memory_usage_bytes = used;
        stats.memory_total_bytes = total;

        // Collect disk I/O (simplified)
        let (read_bps, write_bps) = Self::get_disk_io().await?;
        stats.disk_read_bps = read_bps;
        stats.disk_write_bps = write_bps;

        // Collect network I/O (simplified)
        let (rx_bps, tx_bps) = Self::get_network_io().await?;
        stats.network_rx_bps = rx_bps;
        stats.network_tx_bps = tx_bps;

        // Update uptime
        stats.uptime_seconds = Self::get_uptime().await?;

        Ok(())
    }

    /// Aggregate metrics from operation history
    async fn aggregate_metrics(
        metrics: &Arc<RwLock<TransportMetrics>>,
        operation_history: &Arc<RwLock<VecDeque<OperationRecord>>>,
    ) -> TSMResult<()> {
        let history = operation_history.read().await;
        let mut metrics_guard = metrics.write().await;

        if history.is_empty() {
            return Ok(());
        }

        // Calculate percentile durations
        let mut durations: Vec<u64> = history.iter().map(|r| r.duration_us).collect();
        durations.sort_unstable();

        let len = durations.len();
        if len > 0 {
            metrics_guard.p50_duration_us = durations[len / 2];
            metrics_guard.p95_duration_us = durations[(len * 95) / 100];
            metrics_guard.p99_duration_us = durations[(len * 99) / 100];
        }

        // Calculate operations per second (last minute)
        let one_minute_ago = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap_or_default()
            .as_secs() - 60;

        let recent_operations: Vec<&OperationRecord> = history
            .iter()
            .filter(|r| r.timestamp >= one_minute_ago)
            .collect();

        if !recent_operations.is_empty() {
            metrics_guard.operations_per_second = recent_operations.len() as f64 / 60.0;

            let total_bytes: u64 = recent_operations.iter().map(|r| r.bytes_processed).sum();
            metrics_guard.bytes_per_second = total_bytes as f64 / 60.0;
        }

        Ok(())
    }

    /// Check for performance alerts
    async fn check_performance_alerts(
        metrics: &Arc<RwLock<TransportMetrics>>,
        thresholds: &PerformanceThresholds,
    ) -> TSMResult<()> {
        let metrics_guard = metrics.read().await;

        // Check latency threshold
        if metrics_guard.avg_duration_us > thresholds.max_latency_us as f64 {
            Self::emit_alert(PerformanceAlert {
                timestamp: SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs(),
                alert_type: AlertType::HighLatency,
                severity: AlertSeverity::Warning,
                metric_name: "avg_duration_us".to_string(),
                current_value: metrics_guard.avg_duration_us,
                threshold_value: thresholds.max_latency_us as f64,
                message: format!("Average latency ({:.2}μs) exceeds threshold ({}μs)",
                               metrics_guard.avg_duration_us, thresholds.max_latency_us),
            }).await;
        }

        // Check error rate threshold
        if metrics_guard.error_rate > thresholds.max_error_rate {
            Self::emit_alert(PerformanceAlert {
                timestamp: SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs(),
                alert_type: AlertType::HighErrorRate,
                severity: AlertSeverity::Critical,
                metric_name: "error_rate".to_string(),
                current_value: metrics_guard.error_rate,
                threshold_value: thresholds.max_error_rate,
                message: format!("Error rate ({:.2}%) exceeds threshold ({:.2}%)",
                               metrics_guard.error_rate * 100.0, thresholds.max_error_rate * 100.0),
            }).await;
        }

        // Check throughput threshold
        if metrics_guard.operations_per_second < thresholds.min_throughput_ops {
            Self::emit_alert(PerformanceAlert {
                timestamp: SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs(),
                alert_type: AlertType::LowThroughput,
                severity: AlertSeverity::Warning,
                metric_name: "operations_per_second".to_string(),
                current_value: metrics_guard.operations_per_second,
                threshold_value: thresholds.min_throughput_ops,
                message: format!("Throughput ({:.2} ops/sec) below threshold ({:.2} ops/sec)",
                               metrics_guard.operations_per_second, thresholds.min_throughput_ops),
            }).await;
        }

        // Check memory usage threshold
        if metrics_guard.memory_usage_bytes > thresholds.max_memory_bytes {
            Self::emit_alert(PerformanceAlert {
                timestamp: SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs(),
                alert_type: AlertType::HighMemoryUsage,
                severity: AlertSeverity::Critical,
                metric_name: "memory_usage_bytes".to_string(),
                current_value: metrics_guard.memory_usage_bytes as f64,
                threshold_value: thresholds.max_memory_bytes as f64,
                message: format!("Memory usage ({} MB) exceeds threshold ({} MB)",
                               metrics_guard.memory_usage_bytes / 1024 / 1024,
                               thresholds.max_memory_bytes / 1024 / 1024),
            }).await;
        }

        Ok(())
    }

    /// Emit performance alert
    async fn emit_alert(alert: PerformanceAlert) {
        match alert.severity {
            AlertSeverity::Info => info!("Performance Alert: {}", alert.message),
            AlertSeverity::Warning => warn!("Performance Alert: {}", alert.message),
            AlertSeverity::Critical => error!("Performance Alert: {}", alert.message),
            AlertSeverity::Emergency => error!("EMERGENCY Performance Alert: {}", alert.message),
        }

        // In production, this would also send alerts to monitoring systems
        debug!("Alert details: {:?}", alert);
    }

    // Simplified system metric collection methods (would use proper system APIs in production)

    async fn get_cpu_usage() -> TSMResult<f64> {
        // Placeholder implementation
        Ok(25.0) // 25% CPU usage
    }

    async fn get_memory_usage() -> TSMResult<(u64, u64)> {
        // Placeholder implementation
        Ok((512 * 1024 * 1024, 8 * 1024 * 1024 * 1024)) // 512MB used, 8GB total
    }

    async fn get_disk_io() -> TSMResult<(f64, f64)> {
        // Placeholder implementation
        Ok((1024.0 * 1024.0, 512.0 * 1024.0)) // 1MB/s read, 512KB/s write
    }

    async fn get_network_io() -> TSMResult<(f64, f64)> {
        // Placeholder implementation
        Ok((2048.0 * 1024.0, 1024.0 * 1024.0)) // 2MB/s RX, 1MB/s TX
    }

    async fn get_uptime() -> TSMResult<u64> {
        // Placeholder implementation
        Ok(3600) // 1 hour uptime
    }
}

impl Clone for PerformanceMonitor {
    fn clone(&self) -> Self {
        Self {
            metrics: self.metrics.clone(),
            operation_history: self.operation_history.clone(),
            system_stats: self.system_stats.clone(),
            is_recording: AtomicBool::new(self.is_recording.load(Ordering::Relaxed)),
            start_time: self.start_time,
            config: self.config.clone(),
        }
    }
}

impl PerformanceGuard {
    /// Add bytes processed to the operation
    pub fn add_bytes(&self, bytes: u64) {
        self.bytes_processed.fetch_add(bytes, Ordering::Relaxed);
    }

    /// Set session ID for the operation
    pub fn set_session_id(&mut self, session_id: u64) {
        self.session_id = Some(session_id);
    }
}

impl Drop for PerformanceGuard {
    fn drop(&mut self) {
        let duration = self.start_time.elapsed();
        let bytes = self.bytes_processed.load(Ordering::Relaxed);

        // Record the operation completion
        let monitor = self.monitor.clone();
        let operation_type = self.operation_type.clone();
        let component = self.component.clone();
        let session_id = self.session_id;

        tokio::spawn(async move {
            monitor.record_operation(
                &operation_type,
                &component,
                duration,
                bytes,
                true, // Assume success if no error was explicitly recorded
                None,
                session_id,
            ).await;
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::time::sleep;

    #[tokio::test]
    async fn test_performance_monitor_creation() {
        let monitor = PerformanceMonitor::new().unwrap();
        let metrics = monitor.get_metrics().await;
        assert_eq!(metrics.total_operations, 0);
    }

    #[tokio::test]
    async fn test_operation_tracking() {
        let monitor = PerformanceMonitor::new().unwrap();

        {
            let _guard = monitor.start_operation("test_operation");
            sleep(Duration::from_millis(10)).await;
        }

        // Allow time for async recording
        sleep(Duration::from_millis(100)).await;

        let metrics = monitor.get_metrics().await;
        assert_eq!(metrics.total_operations, 1);
        assert_eq!(metrics.successful_operations, 1);
        assert!(metrics.avg_duration_us > 0.0);
    }

    #[tokio::test]
    async fn test_metrics_export() {
        let monitor = PerformanceMonitor::new().unwrap();

        monitor.record_operation(
            "test_op",
            "test_component",
            Duration::from_millis(100),
            1024,
            true,
            None,
            None,
        ).await;

        let json = monitor.export_metrics_json().await.unwrap();
        assert!(json.contains("total_operations"));
        assert!(json.contains("1"));
    }

    #[tokio::test]
    async fn test_performance_guard() {
        let monitor = PerformanceMonitor::new().unwrap();

        {
            let mut guard = monitor.start_operation_with_component("test_op", "test_component");
            guard.add_bytes(1024);
            guard.set_session_id(12345);
            sleep(Duration::from_millis(5)).await;
        }

        // Allow time for async recording
        sleep(Duration::from_millis(100)).await;

        let metrics = monitor.get_metrics().await;
        assert_eq!(metrics.total_operations, 1);
        assert_eq!(metrics.total_bytes_transferred, 1024);
    }

    #[tokio::test]
    async fn test_operation_history() {
        let config = MonitoringConfig {
            enable_detailed_tracking: true,
            ..Default::default()
        };
        let monitor = PerformanceMonitor::new_with_config(config).unwrap();

        monitor.record_operation(
            "test_op_1",
            "component_1",
            Duration::from_millis(50),
            512,
            true,
            None,
            Some(1),
        ).await;

        monitor.record_operation(
            "test_op_2",
            "component_2",
            Duration::from_millis(75),
            1024,
            false,
            Some("Test error".to_string()),
            Some(2),
        ).await;

        let history = monitor.get_operation_history().await;
        assert_eq!(history.len(), 2);
        assert_eq!(history[0].operation_type, "test_op_1");
        assert_eq!(history[1].operation_type, "test_op_2");
        assert!(history[0].success);
        assert!(!history[1].success);
    }
}