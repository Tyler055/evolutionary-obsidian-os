# Technology Stack

## Primary Language & Framework

- **Python**: Core implementation language with proper package structure (src/obsidian_os/)
- **Package Structure**: Modular architecture with core/, components/, interfaces/, security/, utils/

## Architecture Patterns

- **Binary Communication Protocol**: 64-byte fixed format frames for inter-component communication
- **Cryptographic Security**: Threshold cryptography, mutual attestation, ephemeral key rotation
- **Consensus Systems**: Byzantine fault-tolerant 2/3 consensus for critical decisions
- **Microservices**: Distributed AI components with isolated boundaries

## Key Technologies

- **Machine Learning**:

  - Mixture of Experts (MoE) routing
  - Neural Architecture Search (NAS)
  - Knowledge distillation
  - Early-exit networks
  - Variable precision inference (4-bit to full precision)

- **Security**:

  - MAC (Message Authentication Code) verification
  - Cryptographic attestation and signing
  - Hardware-level protection mechanisms
  - Sandboxed execution environments

- **Performance Optimization**:
  - Multi-tier caching (L0/L1/L2)
  - Speculative execution
  - Dynamic voltage/frequency scaling
  - Hardware accelerator routing (NPUs, edge TPUs)

## Communication Protocol

```python
# Binary Frame Format (64 bytes)
Frame Structure:
[Header|TaskID|Opcode|ParamHash|Confidence|Flags|MAC|Padding]
- Header: 8 bytes (version, timestamp, source_id)
- TaskID: 8 bytes (unique operation identifier)
- Opcode: 2 bytes (operation type)
- ParamHash: 8 bytes (hashed parameters)
- Confidence: 1 byte (0-255 confidence score)
- Flags: 1 byte (priority, encryption, routing hints)
- MAC: 32 bytes (message authentication code)
- Padding: 4 bytes (alignment)
```

## Common Commands

### Development

```bash
# Project setup
python -m pip install -e .
python -m pytest tests/

# Component testing
python -m pytest tests/security/ -v
python -m pytest tests/consensus/ -v
python -m pytest tests/integration/ -v
```

### Security Testing

```bash
# Cryptographic validation
python -m obsidian_os.security.test_attestation
python -m obsidian_os.security.test_consensus

# Taint detection testing
python -m obsidian_os.monitoring.test_integrity
```

### Performance Monitoring

```bash
# Energy and latency metrics
python -m obsidian_os.monitoring.energy_tracker
python -m obsidian_os.monitoring.latency_profiler

# Model drift analysis
python -m obsidian_os.evolution.drift_monitor
```
