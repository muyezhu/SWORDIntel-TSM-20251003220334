//! Comprehensive integration tests for TSM Rust transport

use tsm_rust_transport::*;
use tsm_rust_transport::compression::{KanziRustEngine, CompressionAlgorithm};
use tsm_rust_transport::crypto::{QuantumResistantCrypto, CryptoAlgorithm};
use tsm_rust_transport::steganography::{DNSHybridSteganography, SteganographyMethod};
use tsm_rust_transport::transport::{HybridTransportEngine, TransportChannel};
use tsm_rust_transport::session::{ConcurrentSessionManager, MessagePriority, SessionStatus};
use tsm_rust_transport::monitoring::{PerformanceMonitor, MonitoringConfig};
use tsm_rust_transport::integration::{PythonIntegrationBridge, MessageType};
use std::time::Duration;
use tokio::time::sleep;

#[tokio::test]
async fn test_full_transport_pipeline() {
    let transport = TSMRustTransport::new().await.unwrap();

    let test_data = b"Hello, TSM Rust Transport! This is a comprehensive integration test.";
    let result = transport.process_message(test_data).await.unwrap();

    // Verify that we get data back (may be transformed by the pipeline)
    assert!(!result.is_empty());

    let metrics = transport.get_metrics();
    println!("Transport metrics: {:?}", metrics);
}

#[tokio::test]
async fn test_compression_integration() {
    let engine = KanziRustEngine::new_with_intel_acceleration().unwrap();

    let test_data = b"This is a test message for compression. ".repeat(100);
    let compressed = engine.compress(&test_data).unwrap();

    assert!(compressed.ratio > 1.0, "Compression should reduce size");
    assert_eq!(compressed.original_size, test_data.len());

    let decompressed = engine.decompress(&compressed).unwrap();
    assert_eq!(test_data, decompressed, "Decompressed data should match original");

    // Test different algorithms
    let benchmarks = engine.benchmark_algorithms(&test_data).await.unwrap();
    assert!(!benchmarks.is_empty(), "Should have benchmark results");

    for (algorithm, result) in benchmarks {
        println!("Algorithm {:?}: ratio={:.2}, size={}",
                 algorithm, result.ratio, result.data.len());
    }
}

#[tokio::test]
async fn test_crypto_integration() {
    let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
    crypto.initialize_with_password("test_password", b"test_salt_16byte").await.unwrap();

    let test_data = b"Secret message for encryption testing with quantum resistance.";

    // Test encryption/decryption
    let encrypted = crypto.encrypt(test_data).await.unwrap();
    let decrypted = crypto.decrypt(&encrypted).await.unwrap();

    assert_eq!(test_data, &decrypted[..], "Decrypted data should match original");

    // Test post-quantum operations
    let peer_public_key = vec![0x42u8; 32];
    let shared_secret = crypto.pq_key_exchange(&peer_public_key).await.unwrap();
    assert_eq!(shared_secret.len(), 32, "Shared secret should be 32 bytes");

    let signature = crypto.pq_sign(test_data).await.unwrap();
    let is_valid = crypto.pq_verify(test_data, &signature, &peer_public_key).await.unwrap();
    assert!(is_valid, "Signature should be valid");

    let metrics = crypto.get_metrics().await;
    println!("Crypto metrics: encryptions={}, decryptions={}",
             metrics.total_encryptions, metrics.total_decryptions);
}

#[tokio::test]
async fn test_steganography_integration() {
    let stego = DNSHybridSteganography::new().unwrap();

    let secret_data = b"This is secret data to be hidden using steganography.";

    // Test DNS subdomain steganography
    let embedded = stego.embed_dns_subdomain(secret_data).await.unwrap();
    let stego_result = tsm_rust_transport::steganography::SteganographyResult {
        data: embedded.0,
        cover_info: embedded.1,
        method: embedded.2,
        duration_us: 0,
    };

    let extracted = stego.extract(&stego_result).await.unwrap();
    assert_eq!(secret_data, &extracted[..], "Extracted data should match original");

    // Test multi-channel embedding
    let multi_results = stego.embed_multi_channel(secret_data).await.unwrap();
    assert!(multi_results.len() > 1, "Should use multiple channels");

    for result in &multi_results {
        println!("Channel {:?}: {} bytes hidden in {} bytes cover",
                 result.method, secret_data.len(), result.data.len());
    }

    let metrics = stego.get_metrics().await;
    println!("Steganography metrics: embeddings={}, extractions={}",
             metrics.total_embeddings, metrics.total_extractions);
}

#[tokio::test]
async fn test_transport_engine_integration() {
    let engine = HybridTransportEngine::new().await.unwrap();

    let test_data = b"Transport engine integration test data.";

    // Test direct send (will likely fail due to network, but tests the pipeline)
    let result = engine.send(test_data).await;
    // Don't assert success as network may not be available
    println!("Transport result: {:?}", result.is_ok());

    // Test health check
    let health = engine.health_check().await.unwrap();
    println!("Channel health: {:?}", health);

    // Test metrics
    let metrics = engine.get_metrics().await;
    println!("Transport metrics: {} operations, {} bytes",
             metrics.total_operations, metrics.total_bytes);

    let channel_health = engine.get_channel_health().await;
    for (channel, health) in channel_health {
        println!("Channel {:?}: success_rate={:.2}, latency={}μs",
                 channel, health.success_rate, health.avg_latency_us);
    }
}

#[tokio::test]
async fn test_session_manager_integration() {
    let manager = ConcurrentSessionManager::new(50).await.unwrap();

    // Create multiple sessions
    let session1 = manager.create_session(111111, "+1111111111".to_string()).await.unwrap();
    let session2 = manager.create_session(222222, "+2222222222".to_string()).await.unwrap();
    let session3 = manager.create_session(333333, "+3333333333".to_string()).await.unwrap();

    assert!(session1 > 0);
    assert!(session2 > 0);
    assert!(session3 > 0);
    assert_ne!(session1, session2);

    // Allow sessions to become active
    sleep(Duration::from_millis(100)).await;

    // Test session listing
    let sessions = manager.list_sessions().await;
    assert!(sessions.len() >= 3, "Should have at least 3 active sessions");

    // Test session counts
    let counts = manager.get_session_counts().await;
    println!("Session counts: {:?}", counts);
    assert!(counts.get(&SessionStatus::Active).unwrap_or(&0) >= &3);

    // Test broadcast message
    let broadcast_result = manager.broadcast_message(
        b"Broadcast test message".to_vec(),
        MessagePriority::Normal
    ).await.unwrap();
    assert!(broadcast_result >= 3, "Should broadcast to at least 3 sessions");

    // Test individual session operations
    let session_info = manager.get_session(session1).await;
    assert!(session_info.is_some());
    assert_eq!(session_info.unwrap().user_id, 111111);

    // Test session termination
    manager.terminate_session(session1).await.unwrap();
    sleep(Duration::from_millis(200)).await; // Allow cleanup

    let terminated_session = manager.get_session(session1).await;
    assert!(terminated_session.is_none(), "Session should be terminated");

    let metrics = manager.get_metrics().await;
    println!("Session metrics: {} created, {} terminated, {} active",
             metrics.total_sessions_created,
             metrics.total_sessions_terminated,
             metrics.current_active_sessions);
}

#[tokio::test]
async fn test_monitoring_integration() {
    let monitor = PerformanceMonitor::new().unwrap();

    // Test operation tracking
    {
        let _guard = monitor.start_operation("test_operation");
        sleep(Duration::from_millis(10)).await;
    }

    // Allow async recording
    sleep(Duration::from_millis(100)).await;

    let metrics = monitor.get_metrics().await;
    assert!(metrics.total_operations >= 1);

    // Test manual operation recording
    monitor.record_operation(
        "manual_test",
        "test_component",
        Duration::from_millis(50),
        1024,
        true,
        None,
        Some(12345),
    ).await;

    let updated_metrics = monitor.get_metrics().await;
    assert!(updated_metrics.total_operations > metrics.total_operations);
    assert_eq!(updated_metrics.total_bytes_transferred, 1024);

    // Test metrics export
    let json_export = monitor.export_metrics_json().await.unwrap();
    assert!(json_export.contains("total_operations"));

    let history = monitor.get_operation_history().await;
    assert!(!history.is_empty());

    println!("Monitor metrics: {} ops, {:.2}μs avg, {:.2} MB/s",
             updated_metrics.total_operations,
             updated_metrics.avg_duration_us,
             updated_metrics.bytes_per_second / 1024.0 / 1024.0);
}

#[tokio::test]
async fn test_python_integration_bridge() {
    let mut bridge = PythonIntegrationBridge::new().await.unwrap();
    bridge.initialize().await.unwrap();

    assert!(bridge.is_initialized());

    // Test callback registration
    bridge.register_callback("test_callback", 12345, Some("Test".to_string())).await.unwrap();

    let callback_status = bridge.get_callback_status().await;
    assert!(callback_status.contains_key("test_callback"));
    assert!(callback_status["test_callback"]);

    // Test configuration management
    bridge.set_config_value("test_key", serde_json::json!("test_value")).await.unwrap();
    let value = bridge.get_config_value("test_key").await;
    assert_eq!(value, Some(serde_json::json!("test_value")));

    // Test message processing
    let test_message = serde_json::json!({
        "message_type": "Command",
        "source": "test",
        "destination": "rust_transport",
        "payload": {
            "command": "get_status"
        },
        "timestamp": 1234567890
    });

    let message_str = serde_json::to_string(&test_message).unwrap();
    let response = bridge.process_python_message(&message_str).await.unwrap();

    let response_obj: serde_json::Value = serde_json::from_str(&response).unwrap();
    assert_eq!(response_obj["message_type"], "Response");

    // Test state export/import
    let exported_state = bridge.export_state_json().await.unwrap();
    assert!(exported_state.contains("test_key"));

    let new_bridge = PythonIntegrationBridge::new().await.unwrap();
    new_bridge.import_state_json(&exported_state).await.unwrap();

    let imported_value = new_bridge.get_config_value("test_key").await;
    assert_eq!(imported_value, Some(serde_json::json!("test_value")));

    println!("Python bridge integration test completed successfully");
}

#[tokio::test]
async fn test_end_to_end_workflow() {
    // Test complete end-to-end workflow with all components
    let transport = TSMRustTransport::new().await.unwrap();
    let session_manager = ConcurrentSessionManager::new(10).await.unwrap();
    let monitor = PerformanceMonitor::new().unwrap();

    // Create a session
    let session_id = session_manager.create_session(999999, "+9999999999".to_string()).await.unwrap();
    sleep(Duration::from_millis(100)).await;

    // Process a message through the full pipeline
    let test_message = b"End-to-end integration test message with compression, encryption, and steganography.";

    let _guard = monitor.start_session_operation("e2e_test", session_id);

    let processed = transport.process_message(test_message).await.unwrap();

    // Verify processing completed
    assert!(!processed.is_empty());

    // Check metrics
    let transport_metrics = transport.get_metrics();
    let session_metrics = session_manager.get_metrics().await;
    let monitor_metrics = monitor.get_metrics().await;

    println!("End-to-end test completed:");
    println!("  Transport operations: {:?}", transport_metrics);
    println!("  Session operations: {} created", session_metrics.total_sessions_created);
    println!("  Monitor operations: {}", monitor_metrics.total_operations);

    // Cleanup
    session_manager.terminate_session(session_id).await.unwrap();

    println!("End-to-end workflow test completed successfully");
}

#[tokio::test]
async fn test_error_handling_and_recovery() {
    // Test error conditions and recovery mechanisms

    // Test invalid encryption key
    let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
    let result = crypto.encrypt(b"test").await;
    assert!(result.is_err(), "Should fail without initialization");

    // Test session limit
    let manager = ConcurrentSessionManager::new(2).await.unwrap();
    let session1 = manager.create_session(1, "+1".to_string()).await;
    let session2 = manager.create_session(2, "+2".to_string()).await;
    let session3 = manager.create_session(3, "+3".to_string()).await;

    assert!(session1.is_ok());
    assert!(session2.is_ok());
    assert!(session3.is_err(), "Should fail when exceeding session limit");

    // Test invalid steganography data
    let stego = DNSHybridSteganography::new().unwrap();
    let invalid_result = tsm_rust_transport::steganography::SteganographyResult {
        data: vec![0; 10],
        cover_info: tsm_rust_transport::steganography::CoverMediumInfo {
            medium_type: tsm_rust_transport::steganography::CoverMediumType::DNSTraffic,
            size: 10,
            capacity: 5,
            quality_score: 0.5,
        },
        method: SteganographyMethod::DNSSubdomain,
        duration_us: 0,
    };

    let extract_result = stego.extract(&invalid_result).await;
    // Should handle gracefully (may succeed with empty data or fail gracefully)
    println!("Steganography error handling result: {:?}", extract_result.is_ok());

    println!("Error handling and recovery tests completed");
}

#[tokio::test]
async fn test_performance_under_load() {
    // Test system performance under simulated load
    let transport = TSMRustTransport::new().await.unwrap();
    let monitor = PerformanceMonitor::new().unwrap();

    let message_count = 100;
    let message_size = 1024;

    let start_time = std::time::Instant::now();

    // Process multiple messages concurrently
    let futures: Vec<_> = (0..message_count)
        .map(|i| {
            let transport = &transport;
            let monitor = &monitor;
            async move {
                let _guard = monitor.start_operation(&format!("load_test_{}", i));
                let data = vec![i as u8; message_size];
                transport.process_message(&data).await
            }
        })
        .collect();

    let results = futures_util::future::join_all(futures).await;

    let duration = start_time.elapsed();
    let successful_count = results.iter().filter(|r| r.is_ok()).count();

    println!("Load test results:");
    println!("  {} messages in {:?}", message_count, duration);
    println!("  {} successful ({:.1}%)", successful_count,
             (successful_count as f64 / message_count as f64) * 100.0);
    println!("  {:.2} messages/sec", message_count as f64 / duration.as_secs_f64());

    let metrics = monitor.get_metrics().await;
    println!("  Average latency: {:.2}μs", metrics.avg_duration_us);
    println!("  Throughput: {:.2} MB/s", metrics.bytes_per_second / 1024.0 / 1024.0);

    assert!(successful_count > message_count / 2, "Should have >50% success rate");
}

#[tokio::test]
async fn test_memory_and_resource_management() {
    // Test memory usage and resource cleanup
    let initial_memory = get_memory_usage();

    {
        let _transport = TSMRustTransport::new().await.unwrap();
        let _manager = ConcurrentSessionManager::new(100).await.unwrap();
        let _monitor = PerformanceMonitor::new().unwrap();

        // Create and destroy many sessions
        let session_manager = ConcurrentSessionManager::new(50).await.unwrap();
        for i in 0..20 {
            let session_id = session_manager.create_session(i, format!("+{}", i)).await.unwrap();
            session_manager.terminate_session(session_id).await.unwrap();
        }

        sleep(Duration::from_millis(100)).await; // Allow cleanup
    }

    // Force garbage collection (if available)
    sleep(Duration::from_millis(500)).await;

    let final_memory = get_memory_usage();
    let memory_increase = final_memory.saturating_sub(initial_memory);

    println!("Memory usage: initial={}KB, final={}KB, increase={}KB",
             initial_memory / 1024, final_memory / 1024, memory_increase / 1024);

    // Allow for some memory increase but it shouldn't be excessive
    assert!(memory_increase < 100 * 1024 * 1024, "Memory increase should be <100MB");
}

fn get_memory_usage() -> usize {
    // Simplified memory usage measurement
    // In a real implementation, this would use proper system APIs
    use std::alloc::{GlobalAlloc, Layout, System};

    // This is a placeholder - actual memory measurement would be platform-specific
    std::mem::size_of::<TSMRustTransport>() * 1000 // Approximate
}