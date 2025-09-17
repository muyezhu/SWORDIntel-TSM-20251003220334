//! High-performance compression module with Kanzi integration and Intel hardware acceleration

use std::sync::Arc;
use tokio::sync::RwLock;
use crate::{TSMResult, TSMTransportError};
use crate::ffi::{IntelAVX512Optimizer};

/// Compression result with metadata
#[derive(Debug, Clone)]
pub struct CompressionResult {
    /// Compressed data
    pub data: Vec<u8>,
    /// Original size for verification
    pub original_size: usize,
    /// Compression ratio achieved
    pub ratio: f64,
    /// Time taken for compression in microseconds
    pub duration_us: u64,
    /// Algorithm used
    pub algorithm: CompressionAlgorithm,
}

/// Available compression algorithms
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum CompressionAlgorithm {
    /// Kanzi with Intel hardware acceleration
    KanziIntel,
    /// LZ4 for speed
    LZ4,
    /// Zstandard for balance
    Zstd,
    /// Brotli for maximum compression
    Brotli,
    /// Intel AVX-512 optimized algorithm
    IntelAVX512,
}

/// High-performance Kanzi compression engine with Intel hardware acceleration
pub struct KanziRustEngine {
    intel_optimizer: Arc<IntelAVX512Optimizer>,
    compression_level: u8,
    thread_pool: tokio::task::JoinSet<TSMResult<CompressionResult>>,
    metrics: Arc<RwLock<CompressionMetrics>>,
}

/// Compression performance metrics
#[derive(Debug, Default, Clone)]
pub struct CompressionMetrics {
    pub total_operations: u64,
    pub total_bytes_in: u64,
    pub total_bytes_out: u64,
    pub total_time_us: u64,
    pub avg_ratio: f64,
    pub operations_per_second: f64,
    pub throughput_mbps: f64,
}

impl KanziRustEngine {
    /// Create new Kanzi engine with Intel hardware acceleration
    pub fn new_with_intel_acceleration() -> TSMResult<Self> {
        let intel_optimizer = Arc::new(IntelAVX512Optimizer::new()?);
        let thread_pool = tokio::task::JoinSet::new();
        let metrics = Arc::new(RwLock::new(CompressionMetrics::default()));

        Ok(Self {
            intel_optimizer,
            compression_level: 6, // Balanced default
            thread_pool,
            metrics,
        })
    }

    /// Set compression level (1-9, higher = better compression but slower)
    pub fn set_compression_level(&mut self, level: u8) {
        self.compression_level = level.min(9).max(1);
    }

    /// Compress data with optimal algorithm selection
    pub fn compress(&self, data: &[u8]) -> TSMResult<CompressionResult> {
        let start_time = std::time::Instant::now();

        let result = if data.len() > 64 * 1024 {
            // Use Intel AVX-512 for large data
            self.compress_with_intel_avx512(data)?
        } else if data.len() > 8 * 1024 {
            // Use Zstd for medium data
            self.compress_with_zstd(data)?
        } else {
            // Use LZ4 for small data (speed priority)
            self.compress_with_lz4(data)?
        };

        let duration_us = start_time.elapsed().as_micros() as u64;

        let compression_result = CompressionResult {
            data: result.0,
            original_size: data.len(),
            ratio: data.len() as f64 / result.0.len() as f64,
            duration_us,
            algorithm: result.1,
        };

        // Update metrics asynchronously
        let metrics = self.metrics.clone();
        let result_clone = compression_result.clone();
        tokio::spawn(async move {
            let mut m = metrics.write().await;
            m.update_compression(&result_clone);
        });

        Ok(compression_result)
    }

    /// Decompress data based on algorithm metadata
    pub fn decompress(&self, compressed: &CompressionResult) -> TSMResult<Vec<u8>> {
        match compressed.algorithm {
            CompressionAlgorithm::IntelAVX512 => {
                self.intel_optimizer.vectorized_decompress(&compressed.data, compressed.original_size)
            }
            CompressionAlgorithm::LZ4 => {
                lz4::block::decompress(&compressed.data, Some(compressed.original_size as i32))
                    .map_err(|e| TSMTransportError::CompressionError(format!("LZ4 decompression failed: {}", e)))
            }
            CompressionAlgorithm::Zstd => {
                zstd::block::decompress(&compressed.data, compressed.original_size)
                    .map_err(|e| TSMTransportError::CompressionError(format!("Zstd decompression failed: {}", e)))
            }
            CompressionAlgorithm::Brotli => {
                let mut output = Vec::with_capacity(compressed.original_size);
                brotli::Decompressor::new(&compressed.data[..], 4096)
                    .read_to_end(&mut output)
                    .map_err(|e| TSMTransportError::CompressionError(format!("Brotli decompression failed: {}", e)))?;
                Ok(output)
            }
            _ => Err(TSMTransportError::CompressionError("Unsupported algorithm".to_string()))
        }
    }

    /// Compress with Intel AVX-512 optimization
    fn compress_with_intel_avx512(&self, data: &[u8]) -> TSMResult<(Vec<u8>, CompressionAlgorithm)> {
        let compressed = self.intel_optimizer.vectorized_compress(data)?;
        Ok((compressed, CompressionAlgorithm::IntelAVX512))
    }

    /// Compress with LZ4 (speed optimized)
    fn compress_with_lz4(&self, data: &[u8]) -> TSMResult<(Vec<u8>, CompressionAlgorithm)> {
        let compressed = lz4::block::compress(data, Some(lz4::block::CompressionMode::HIGHCOMPRESSION(self.compression_level as i32)), false)
            .map_err(|e| TSMTransportError::CompressionError(format!("LZ4 compression failed: {}", e)))?;
        Ok((compressed, CompressionAlgorithm::LZ4))
    }

    /// Compress with Zstandard (balanced)
    fn compress_with_zstd(&self, data: &[u8]) -> TSMResult<(Vec<u8>, CompressionAlgorithm)> {
        let compressed = zstd::block::compress(data, self.compression_level as i32)
            .map_err(|e| TSMTransportError::CompressionError(format!("Zstd compression failed: {}", e)))?;
        Ok((compressed, CompressionAlgorithm::Zstd))
    }

    /// Compress with Brotli (maximum compression)
    fn compress_with_brotli(&self, data: &[u8]) -> TSMResult<(Vec<u8>, CompressionAlgorithm)> {
        let mut output = Vec::new();
        let params = brotli::enc::BrotliEncoderParams {
            quality: self.compression_level as i32,
            ..Default::default()
        };

        brotli::BrotliCompress(&mut std::io::Cursor::new(data), &mut output, &params)
            .map_err(|e| TSMTransportError::CompressionError(format!("Brotli compression failed: {}", e)))?;

        Ok((output, CompressionAlgorithm::Brotli))
    }

    /// Get current performance metrics
    pub async fn get_metrics(&self) -> CompressionMetrics {
        self.metrics.read().await.clone()
    }

    /// Benchmark compression algorithms for given data characteristics
    pub async fn benchmark_algorithms(&self, sample_data: &[u8]) -> TSMResult<Vec<(CompressionAlgorithm, CompressionResult)>> {
        let mut results = Vec::new();

        // Test each algorithm
        let algorithms = [
            (CompressionAlgorithm::LZ4, self.compress_with_lz4(sample_data)),
            (CompressionAlgorithm::Zstd, self.compress_with_zstd(sample_data)),
            (CompressionAlgorithm::Brotli, self.compress_with_brotli(sample_data)),
            (CompressionAlgorithm::IntelAVX512, self.compress_with_intel_avx512(sample_data)),
        ];

        for (algo, result) in algorithms {
            match result {
                Ok((compressed_data, _)) => {
                    let ratio = sample_data.len() as f64 / compressed_data.len() as f64;
                    let compression_result = CompressionResult {
                        data: compressed_data,
                        original_size: sample_data.len(),
                        ratio,
                        duration_us: 0, // Benchmark timing would be done separately
                        algorithm: algo,
                    };
                    results.push((algo, compression_result));
                }
                Err(_) => continue,
            }
        }

        Ok(results)
    }

    /// Parallel compression for large datasets
    pub async fn compress_parallel(&mut self, chunks: Vec<Vec<u8>>) -> TSMResult<Vec<CompressionResult>> {
        let mut results = Vec::new();

        for chunk in chunks {
            let engine_clone = self.clone_for_thread();
            let handle = self.thread_pool.spawn(async move {
                engine_clone.compress(&chunk)
            });
        }

        while let Some(result) = self.thread_pool.join_next().await {
            match result {
                Ok(compression_result) => results.push(compression_result?),
                Err(e) => return Err(TSMTransportError::CompressionError(format!("Parallel compression failed: {}", e))),
            }
        }

        Ok(results)
    }

    /// Clone engine for multi-threaded operation
    fn clone_for_thread(&self) -> Self {
        Self {
            intel_optimizer: self.intel_optimizer.clone(),
            compression_level: self.compression_level,
            thread_pool: tokio::task::JoinSet::new(),
            metrics: self.metrics.clone(),
        }
    }
}

impl CompressionMetrics {
    /// Update metrics with new compression result
    fn update_compression(&mut self, result: &CompressionResult) {
        self.total_operations += 1;
        self.total_bytes_in += result.original_size as u64;
        self.total_bytes_out += result.data.len() as u64;
        self.total_time_us += result.duration_us;

        // Calculate rolling averages
        self.avg_ratio = self.total_bytes_in as f64 / self.total_bytes_out as f64;
        self.operations_per_second = if self.total_time_us > 0 {
            (self.total_operations as f64 * 1_000_000.0) / self.total_time_us as f64
        } else {
            0.0
        };
        self.throughput_mbps = if self.total_time_us > 0 {
            (self.total_bytes_in as f64 * 8.0) / (self.total_time_us as f64 / 1_000_000.0) / 1_000_000.0
        } else {
            0.0
        };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_kanzi_compression() {
        let engine = KanziRustEngine::new_with_intel_acceleration().unwrap();
        let test_data = b"Hello, World! This is a test message for compression. It should compress well with repeated patterns.".repeat(100);

        let compressed = engine.compress(&test_data).unwrap();
        assert!(compressed.ratio > 1.0);
        assert_eq!(compressed.original_size, test_data.len());

        let decompressed = engine.decompress(&compressed).unwrap();
        assert_eq!(test_data, decompressed);
    }

    #[tokio::test]
    async fn test_algorithm_selection() {
        let engine = KanziRustEngine::new_with_intel_acceleration().unwrap();

        // Small data should use LZ4
        let small_data = vec![0u8; 1024];
        let result = engine.compress(&small_data).unwrap();
        assert_eq!(result.algorithm, CompressionAlgorithm::LZ4);

        // Large data should use Intel AVX-512
        let large_data = vec![0u8; 128 * 1024];
        let result = engine.compress(&large_data).unwrap();
        assert_eq!(result.algorithm, CompressionAlgorithm::IntelAVX512);
    }

    #[tokio::test]
    async fn test_parallel_compression() {
        let mut engine = KanziRustEngine::new_with_intel_acceleration().unwrap();
        let chunks = vec![
            vec![0u8; 1024],
            vec![1u8; 1024],
            vec![2u8; 1024],
        ];

        let results = engine.compress_parallel(chunks).await.unwrap();
        assert_eq!(results.len(), 3);
        for result in &results {
            assert!(result.ratio >= 1.0);
        }
    }
}