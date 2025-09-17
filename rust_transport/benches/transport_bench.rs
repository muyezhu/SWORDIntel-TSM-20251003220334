use criterion::{black_box, criterion_group, criterion_main, Criterion, BenchmarkId, Throughput};
use tsm_rust_transport::transport::{HybridTransportEngine, TransportChannel};
use tsm_rust_transport::session::{ConcurrentSessionManager, MessagePriority};
use tsm_rust_transport::steganography::DNSHybridSteganography;
use tokio::runtime::Runtime;
use std::time::Duration;

fn benchmark_transport_channels(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let engine = rt.block_on(async {
        HybridTransportEngine::new().await.unwrap()
    });

    let test_data_sizes = vec![512, 4096, 32768, 262144]; // 512B to 256KB
    let channels = vec![
        TransportChannel::DNSOverUDP,
        TransportChannel::DNSOverHTTPS,
        TransportChannel::HTTPSDirect,
    ];

    for channel in channels {
        let mut group = c.benchmark_group(format!("transport_{:?}", channel));

        for &size in &test_data_sizes {
            let data = generate_transport_data(size);

            group.throughput(Throughput::Bytes(size as u64));
            group.bench_with_input(
                BenchmarkId::new("send", size),
                &data,
                |b, data| {
                    b.to_async(&rt).iter(|| async {
                        let result = engine.send_via_channel(black_box(data), channel).await;
                        black_box(result)
                    })
                },
            );
        }

        group.finish();
    }
}

fn benchmark_full_transport_pipeline(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let engine = rt.block_on(async {
        HybridTransportEngine::new().await.unwrap()
    });

    let mut group = c.benchmark_group("full_transport_pipeline");

    let test_data_sizes = vec![1024, 8192, 65536, 524288]; // 1KB to 512KB

    for &size in &test_data_sizes {
        let data = generate_transport_data(size);

        group.throughput(Throughput::Bytes(size as u64));
        group.bench_with_input(
            BenchmarkId::new("full_pipeline", size),
            &data,
            |b, data| {
                b.to_async(&rt).iter(|| async {
                    let result = engine.send(black_box(data)).await;
                    black_box(result)
                })
            },
        );
    }

    group.finish();
}

fn benchmark_concurrent_transport(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let engine = rt.block_on(async {
        std::sync::Arc::new(HybridTransportEngine::new().await.unwrap())
    });

    let mut group = c.benchmark_group("concurrent_transport");
    let concurrent_requests = vec![1, 2, 4, 8, 16, 32];
    let test_data = generate_transport_data(4096); // 4KB per request

    for &concurrency in &concurrent_requests {
        group.bench_with_input(
            BenchmarkId::new("concurrent_send", concurrency),
            &concurrency,
            |b, &concurrency| {
                b.to_async(&rt).iter(|| async {
                    let futures: Vec<_> = (0..concurrency)
                        .map(|_| {
                            let engine = engine.clone();
                            let data = test_data.clone();
                            async move {
                                engine.send(&data).await
                            }
                        })
                        .collect();

                    let results = futures_util::future::join_all(futures).await;
                    black_box(results)
                })
            },
        );
    }

    group.finish();
}

fn benchmark_session_management(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();

    let mut group = c.benchmark_group("session_management");

    // Benchmark session creation
    group.bench_function("session_creation", |b| {
        b.to_async(&rt).iter(|| async {
            let manager = ConcurrentSessionManager::new(100).await.unwrap();
            let session_id = manager.create_session(12345, "+1234567890".to_string()).await.unwrap();
            black_box(session_id)
        })
    });

    // Benchmark message sending
    let manager = rt.block_on(async {
        let manager = ConcurrentSessionManager::new(100).await.unwrap();
        let _session_id = manager.create_session(12345, "+1234567890".to_string()).await.unwrap();
        std::sync::Arc::new(manager)
    });

    group.bench_function("message_send", |b| {
        b.to_async(&rt).iter(|| async {
            let message = b"Test message for session benchmarking".to_vec();
            // Note: This will likely timeout in benchmark environment, but measures overhead
            let _result = tokio::time::timeout(
                Duration::from_millis(100),
                manager.send_message(1, black_box(message), MessagePriority::Normal)
            ).await;
        })
    });

    // Benchmark concurrent session operations
    let concurrent_sessions = vec![10, 50, 100, 250, 500];

    for &session_count in &concurrent_sessions {
        group.bench_with_input(
            BenchmarkId::new("concurrent_sessions", session_count),
            &session_count,
            |b, &session_count| {
                b.to_async(&rt).iter(|| async {
                    let manager = ConcurrentSessionManager::new(session_count).await.unwrap();

                    let futures: Vec<_> = (0..session_count)
                        .map(|i| {
                            let manager = &manager;
                            async move {
                                manager.create_session(i as i64, format!("+123456789{}", i)).await
                            }
                        })
                        .collect();

                    let results = futures_util::future::join_all(futures).await;
                    black_box(results)
                })
            },
        );
    }

    group.finish();
}

fn benchmark_steganography(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let stego = rt.block_on(async {
        DNSHybridSteganography::new().unwrap()
    });

    let mut group = c.benchmark_group("steganography_performance");

    let test_data_sizes = vec![128, 512, 1024, 4096]; // Smaller sizes for steganography

    for &size in &test_data_sizes {
        let data = generate_transport_data(size);

        group.throughput(Throughput::Bytes(size as u64));
        group.bench_with_input(
            BenchmarkId::new("embed", size),
            &data,
            |b, data| {
                b.to_async(&rt).iter(|| async {
                    let result = stego.embed(black_box(data)).await.unwrap();
                    black_box(result)
                })
            },
        );

        // Benchmark extraction
        let embedded = rt.block_on(stego.embed(&data)).unwrap();
        group.bench_with_input(
            BenchmarkId::new("extract", size),
            &embedded,
            |b, embedded| {
                b.to_async(&rt).iter(|| async {
                    let result = stego.extract(black_box(embedded)).await.unwrap();
                    black_box(result)
                })
            },
        );
    }

    group.finish();
}

fn benchmark_transport_health_monitoring(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let engine = rt.block_on(async {
        HybridTransportEngine::new().await.unwrap()
    });

    let mut group = c.benchmark_group("transport_monitoring");

    // Benchmark health checks
    group.bench_function("health_check", |b| {
        b.to_async(&rt).iter(|| async {
            let health = engine.health_check().await.unwrap();
            black_box(health)
        })
    });

    // Benchmark metrics collection
    group.bench_function("get_metrics", |b| {
        b.to_async(&rt).iter(|| async {
            let metrics = engine.get_metrics().await;
            black_box(metrics)
        })
    });

    // Benchmark channel health status
    group.bench_function("get_channel_health", |b| {
        b.to_async(&rt).iter(|| async {
            let health = engine.get_channel_health().await;
            black_box(health)
        })
    });

    group.finish();
}

fn benchmark_adaptive_transport(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let engine = rt.block_on(async {
        HybridTransportEngine::new().await.unwrap()
    });

    let mut group = c.benchmark_group("adaptive_transport");

    // Benchmark channel selection for different data sizes
    let data_sizes = vec![256, 2048, 16384, 131072, 1048576]; // 256B to 1MB

    for &size in &data_sizes {
        group.bench_with_input(
            BenchmarkId::new("adaptive_send", size),
            &size,
            |b, &size| {
                b.to_async(&rt).iter(|| async {
                    let data = generate_transport_data(size);
                    let result = engine.send(black_box(&data)).await;
                    black_box(result)
                })
            },
        );
    }

    group.finish();
}

fn benchmark_transport_error_handling(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let engine = rt.block_on(async {
        HybridTransportEngine::new().await.unwrap()
    });

    let mut group = c.benchmark_group("transport_error_handling");

    // Benchmark retry logic with simulated failures
    group.bench_function("retry_logic", |b| {
        b.to_async(&rt).iter(|| async {
            let data = generate_transport_data(1024);
            // This will likely fail but measures retry overhead
            let _result = engine.send(&data).await;
        })
    });

    group.finish();
}

fn generate_transport_data(size: usize) -> Vec<u8> {
    use rand::{Rng, SeedableRng};
    use rand_chacha::ChaCha20Rng;

    let mut rng = ChaCha20Rng::seed_from_u64(42);
    (0..size).map(|_| rng.gen()).collect()
}

criterion_group!(
    transport_benches,
    benchmark_transport_channels,
    benchmark_full_transport_pipeline,
    benchmark_concurrent_transport,
    benchmark_session_management,
    benchmark_steganography,
    benchmark_transport_health_monitoring,
    benchmark_adaptive_transport,
    benchmark_transport_error_handling
);
criterion_main!(transport_benches);