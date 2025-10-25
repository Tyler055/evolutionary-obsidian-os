# ObsidianOS Troubleshooting Guide

## Common Issues and Solutions

### System Startup Issues

#### 1. System Fails to Start

**Symptoms:**

- ObsidianOS doesn't initialize
- Components fail to load
- Timeout errors during startup

**Diagnosis:**

```bash
# Check system logs
tail -f ~/.obsidian_os/logs/system.log

# Verify configuration
python -m obsidian_os.config.validate

# Check dependencies
python -m obsidian_os.utils.dependency_check
```

**Solutions:**

1. **Configuration Issues:**

   ```bash
   # Reset to default configuration
   python -m obsidian_os.config.reset_defaults

   # Regenerate configuration
   python -m obsidian_os.setup.init_config --force
   ```

2. **Missing Dependencies:**

   ```bash
   # Reinstall dependencies
   pip install -e . --force-reinstall

   # Check Python version
   python --version  # Should be 3.9+
   ```

3. **Permission Problems:**
   ```bash
   # Fix file permissions
   chmod -R 755 ~/.obsidian_os/
   chmod 600 ~/.obsidian_os/config/*.yaml
   ```

#### 2. Component Initialization Failures

**Symptoms:**

- Specific components fail to start
- Partial system functionality
- Component timeout errors

**Diagnosis:**

```bash
# Check component status
python -m obsidian_os.components.status --all

# View component logs
tail -f ~/.obsidian_os/logs/components/<component_name>.log

# Test component individually
python -m obsidian_os.components.test --component <name>
```

**Solutions:**

1. **Cryptographic Key Issues:**

   ```bash
   # Regenerate component keys
   python -m obsidian_os.security.regenerate_keys --component <name>

   # Verify key integrity
   python -m obsidian_os.security.verify_keys
   ```

2. **Resource Constraints:**

   ```bash
   # Check resource usage
   python -m obsidian_os.resources.usage

   # Adjust resource limits
   python -m obsidian_os.config.adjust_resources --memory 8GB
   ```

3. **Network Issues:**

   ```bash
   # Test internal communication
   python -m obsidian_os.network.test_connectivity

   # Reset network configuration
   python -m obsidian_os.network.reset_config
   ```

### Communication and Consensus Issues

#### 1. Bridger Consensus Failures

**Symptoms:**

- Consensus timeouts
- Byzantine fault detection
- Inter-component communication failures

**Diagnosis:**

```bash
# Check Bridger status
python -m obsidian_os.bridger.status --detailed

# View consensus logs
grep "consensus" ~/.obsidian_os/logs/components/bridger.log

# Test consensus mechanism
python -m obsidian_os.bridger.test_consensus
```

**Solutions:**

1. **Node Synchronization Issues:**

   ```bash
   # Reset Bridger nodes
   python -m obsidian_os.bridger.reset_nodes

   # Force synchronization
   python -m obsidian_os.bridger.force_sync
   ```

2. **Network Partition:**

   ```bash
   # Check network connectivity
   python -m obsidian_os.network.check_partition

   # Restart network layer
   python -m obsidian_os.network.restart
   ```

3. **Corrupted State:**

   ```bash
   # Restore from golden image
   python -m obsidian_os.recovery.restore_consensus_state

   # Rebuild consensus from scratch
   python -m obsidian_os.bridger.rebuild_consensus
   ```

#### 2. Binary Frame Communication Errors

**Symptoms:**

- Frame validation failures
- MAC verification errors
- Communication timeouts

**Diagnosis:**

```bash
# Check frame statistics
python -m obsidian_os.communication.frame_stats

# Test frame validation
python -m obsidian_os.communication.test_frames

# Monitor frame traffic
python -m obsidian_os.communication.monitor --live
```

**Solutions:**

1. **Key Synchronization:**

   ```bash
   # Synchronize encryption keys
   python -m obsidian_os.security.sync_keys

   # Force key rotation
   python -m obsidian_os.security.rotate_keys --emergency
   ```

2. **Frame Corruption:**

   ```bash
   # Reset communication channels
   python -m obsidian_os.communication.reset_channels

   # Clear frame buffers
   python -m obsidian_os.communication.clear_buffers
   ```

### Security and Taint Detection Issues

#### 1. False Positive Taint Detection

**Symptoms:**

- Components incorrectly marked as tainted
- Excessive quarantine actions
- System performance degradation

**Diagnosis:**

```bash
# Check taint levels
python -m obsidian_os.security.taint_status --detailed

# Review taint detection logs
grep "taint" ~/.obsidian_os/logs/security.log

# Analyze taint patterns
python -m obsidian_os.security.analyze_taint_patterns
```

**Solutions:**

1. **Adjust Taint Thresholds:**

   ```bash
   # Increase taint threshold
   python -m obsidian_os.config.set_taint_threshold 0.5

   # Recalibrate detection algorithms
   python -m obsidian_os.security.recalibrate_taint_detection
   ```

2. **Reset Taint State:**

   ```bash
   # Clear taint history
   python -m obsidian_os.security.clear_taint_history

   # Restore clean component state
   python -m obsidian_os.security.restore_clean_state --component <name>
   ```

#### 2. Ten-Minute Covenant Activation Issues

**Symptoms:**

- Covenant protocol triggers unexpectedly
- Deliberation timeouts
- Voting inconsistencies

**Diagnosis:**

```bash
# Check covenant status
python -m obsidian_os.covenant.status --verbose

# Review deliberation logs
tail -f ~/.obsidian_os/logs/covenant.log

# Test covenant mechanism
python -m obsidian_os.covenant.test --dry-run
```

**Solutions:**

1. **Reset Covenant State:**

   ```bash
   # Cancel active deliberation
   python -m obsidian_os.covenant.cancel_deliberation

   # Reset covenant protocol
   python -m obsidian_os.covenant.reset
   ```

2. **Fix Voting Issues:**

   ```bash
   # Verify component voting capability
   python -m obsidian_os.covenant.verify_voters

   # Recalibrate voting thresholds
   python -m obsidian_os.covenant.recalibrate_voting
   ```

### Performance Issues

#### 1. High Latency and Poor Response Times

**Symptoms:**

- Slow response times
- High P95/P99 latencies
- User experience degradation

**Diagnosis:**

```bash
# Check latency metrics
python -m obsidian_os.monitoring.latency_analysis

# Profile performance bottlenecks
python -m obsidian_os.profiling.bottleneck_analysis

# Monitor resource usage
python -m obsidian_os.monitoring.resource_usage --live
```

**Solutions:**

1. **Optimize Adaptive Fidelity:**

   ```bash
   # Adjust fidelity thresholds
   python -m obsidian_os.fidelity.optimize_thresholds

   # Reset to aggressive optimization
   python -m obsidian_os.fidelity.set_aggressive_mode
   ```

2. **Cache Optimization:**

   ```bash
   # Clear and rebuild caches
   python -m obsidian_os.cache.rebuild_all

   # Optimize cache allocation
   python -m obsidian_os.cache.optimize_allocation
   ```

3. **Resource Reallocation:**

   ```bash
   # Increase resource limits
   python -m obsidian_os.resources.increase_limits

   # Rebalance component resources
   python -m obsidian_os.resources.rebalance
   ```

#### 2. High Energy Consumption

**Symptoms:**

- Excessive power usage
- Thermal throttling
- Battery drain (mobile devices)

**Diagnosis:**

```bash
# Check energy consumption
python -m obsidian_os.monitoring.energy_analysis

# Profile power usage by component
python -m obsidian_os.profiling.power_profile

# Monitor thermal status
python -m obsidian_os.monitoring.thermal_status
```

**Solutions:**

1. **Enable Power Saving:**

   ```bash
   # Activate power saving mode
   python -m obsidian_os.power.enable_saving_mode

   # Reduce computational intensity
   python -m obsidian_os.fidelity.reduce_intensity
   ```

2. **Optimize Hardware Usage:**

   ```bash
   # Enable dynamic voltage scaling
   python -m obsidian_os.hardware.enable_dvfs

   # Optimize accelerator usage
   python -m obsidian_os.hardware.optimize_accelerators
   ```

### Cache and Memory Issues

#### 1. Cache Miss Rates Too High

**Symptoms:**

- Poor prefetch performance
- High cache miss rates
- Increased latency

**Diagnosis:**

```bash
# Analyze cache performance
python -m obsidian_os.cache.performance_analysis

# Check prefetch accuracy
python -m obsidian_os.prefetch.accuracy_report

# Monitor cache hit rates
python -m obsidian_os.cache.hit_rate_monitor
```

**Solutions:**

1. **Tune Cache Parameters:**

   ```bash
   # Increase cache sizes
   python -m obsidian_os.cache.increase_sizes --l1 512MB --l2 8GB

   # Adjust prefetch aggressiveness
   python -m obsidian_os.prefetch.increase_aggressiveness
   ```

2. **Optimize Cache Strategy:**

   ```bash
   # Switch cache eviction policy
   python -m obsidian_os.cache.set_eviction_policy LRU

   # Rebuild cache indices
   python -m obsidian_os.cache.rebuild_indices
   ```

#### 2. Memory Leaks and High Memory Usage

**Symptoms:**

- Continuously increasing memory usage
- Out of memory errors
- System slowdown over time

**Diagnosis:**

```bash
# Monitor memory usage
python -m obsidian_os.monitoring.memory_monitor --detailed

# Profile memory leaks
python -m obsidian_os.profiling.memory_leak_detection

# Check component memory usage
python -m obsidian_os.components.memory_usage
```

**Solutions:**

1. **Force Garbage Collection:**

   ```bash
   # Trigger garbage collection
   python -m obsidian_os.memory.force_gc

   # Clear unused caches
   python -m obsidian_os.memory.clear_unused_caches
   ```

2. **Restart Affected Components:**

   ```bash
   # Restart high-memory components
   python -m obsidian_os.components.restart --high-memory

   # Reset memory allocators
   python -m obsidian_os.memory.reset_allocators
   ```

### Evolution and Model Issues

#### 1. Model Drift Detection

**Symptoms:**

- Degraded model performance
- High KL divergence values
- Inconsistent outputs

**Diagnosis:**

```bash
# Check model drift metrics
python -m obsidian_os.evolution.drift_analysis

# Compare with baseline models
python -m obsidian_os.evolution.baseline_comparison

# Analyze performance degradation
python -m obsidian_os.evolution.performance_analysis
```

**Solutions:**

1. **Rollback to Stable Model:**

   ```bash
   # Rollback to previous version
   python -m obsidian_os.evolution.rollback --component <name>

   # Restore from golden image
   python -m obsidian_os.recovery.restore_golden_image
   ```

2. **Retrain Models:**

   ```bash
   # Trigger model retraining
   python -m obsidian_os.evolution.retrain --component <name>

   # Reset to baseline models
   python -m obsidian_os.evolution.reset_to_baseline
   ```

#### 2. Evolution Pipeline Failures

**Symptoms:**

- Evolution cycles fail to complete
- Model deployment errors
- Attestation failures

**Diagnosis:**

```bash
# Check evolution pipeline status
python -m obsidian_os.evolution.pipeline_status

# Review evolution logs
tail -f ~/.obsidian_os/logs/evolution.log

# Test evolution components
python -m obsidian_os.evolution.test_pipeline
```

**Solutions:**

1. **Reset Evolution Pipeline:**

   ```bash
   # Pause evolution
   python -m obsidian_os.evolution.pause

   # Clear pipeline state
   python -m obsidian_os.evolution.clear_pipeline_state

   # Resume evolution
   python -m obsidian_os.evolution.resume
   ```

2. **Fix Attestation Issues:**

   ```bash
   # Regenerate attestation keys
   python -m obsidian_os.security.regenerate_attestation_keys

   # Reset attestation chain
   python -m obsidian_os.security.reset_attestation_chain
   ```

## Emergency Procedures

### System Recovery

#### 1. Complete System Failure

```bash
# Emergency shutdown
python -m obsidian_os.emergency.shutdown --force

# Boot into safe mode
python -m obsidian_os.emergency.safe_boot

# Restore from backup
python -m obsidian_os.backup.emergency_restore

# Verify system integrity
python -m obsidian_os.utils.integrity_check --full
```

#### 2. Partial System Recovery

```bash
# Identify failed components
python -m obsidian_os.diagnostics.identify_failures

# Isolate failed components
python -m obsidian_os.emergency.isolate_failures

# Replace with backup components
python -m obsidian_os.emergency.deploy_backups

# Verify recovery success
python -m obsidian_os.diagnostics.verify_recovery
```

### Security Incidents

#### 1. Suspected Compromise

```bash
# Activate security lockdown
python -m obsidian_os.security.lockdown

# Isolate all components
python -m obsidian_os.security.isolate_all

# Generate security report
python -m obsidian_os.security.incident_report

# Initiate recovery procedures
python -m obsidian_os.security.initiate_recovery
```

#### 2. Data Integrity Issues

```bash
# Check data integrity
python -m obsidian_os.integrity.check_all_data

# Identify corrupted components
python -m obsidian_os.integrity.identify_corruption

# Restore from clean backups
python -m obsidian_os.recovery.restore_clean_data

# Verify restoration success
python -m obsidian_os.integrity.verify_restoration
```

## Diagnostic Tools

### System Diagnostics

```bash
# Comprehensive system check
python -m obsidian_os.diagnostics.full_system_check

# Component health assessment
python -m obsidian_os.diagnostics.component_health

# Network connectivity test
python -m obsidian_os.diagnostics.network_test

# Performance benchmark
python -m obsidian_os.diagnostics.performance_benchmark
```

### Log Analysis Tools

```bash
# Search for error patterns
python -m obsidian_os.logs.error_pattern_search

# Generate diagnostic report
python -m obsidian_os.logs.diagnostic_report

# Analyze system behavior
python -m obsidian_os.logs.behavior_analysis

# Export logs for external analysis
python -m obsidian_os.logs.export_for_analysis
```

## Getting Help

### Internal Resources

1. **System Documentation**: Check `docs/` directory for detailed guides
2. **Log Files**: Review component-specific logs in `~/.obsidian_os/logs/`
3. **Configuration**: Validate settings in `~/.obsidian_os/config/`
4. **Diagnostic Tools**: Use built-in diagnostic commands

### External Support

1. **Community Forums**: Post issues with diagnostic output
2. **Bug Reports**: Include system logs and configuration
3. **Security Issues**: Use secure channels for security-related problems
4. **Feature Requests**: Submit through official channels

### Information to Include in Support Requests

1. **System Information**:

   ```bash
   python -m obsidian_os.utils.system_info
   ```

2. **Error Logs**:

   ```bash
   python -m obsidian_os.logs.collect_error_logs
   ```

3. **Configuration**:

   ```bash
   python -m obsidian_os.config.export_sanitized
   ```

4. **Diagnostic Output**:
   ```bash
   python -m obsidian_os.diagnostics.support_package
   ```
