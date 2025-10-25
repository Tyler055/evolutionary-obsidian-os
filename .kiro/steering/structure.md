# Project Structure

## Root Directory Organization

```
src/obsidian_os/           # Main package directory
├── core/                  # Core system components
├── components/            # AI component implementations
├── interfaces/            # Communication interfaces
├── security/              # Security and cryptography
├── utils/                 # Utility functions
└── __init__.py

.kiro/                     # Kiro IDE configuration
├── specs/                 # Project specifications
└── steering/              # AI assistant guidance

tests/                     # Test suite
├── security/              # Security component tests
├── consensus/             # Consensus mechanism tests
├── integration/           # End-to-end tests
└── performance/           # Performance benchmarks
```

## Core Architecture Layers

### Tier 0: Core Governance

- `src/obsidian_os/core/super_ai_alpha.py` - Logic Director
- `src/obsidian_os/core/super_ai_omega.py` - Stability Director
- `src/obsidian_os/core/bridger.py` - Security consensus system

### Tier 1: Specialized Components

- `src/obsidian_os/components/sentinel.py` - Input monitoring
- `src/obsidian_os/components/interpreter.py` - Language understanding
- `src/obsidian_os/components/architect.py` - Task execution
- `src/obsidian_os/components/warden.py` - Security enforcement
- `src/obsidian_os/components/chronicler.py` - State management
- `src/obsidian_os/components/umbra.py` - Adaptive governance

### Tier 2: Interface Layer

- `src/obsidian_os/interfaces/persona.py` - Human interface
- `src/obsidian_os/interfaces/relay_network.py` - Predictive routing

## Security & Communication

- `src/obsidian_os/security/binary_frame.py` - Communication protocol
- `src/obsidian_os/security/cryptography.py` - Encryption and attestation
- `src/obsidian_os/security/consensus.py` - Byzantine fault tolerance
- `src/obsidian_os/security/covenant.py` - Ten-Minute Covenant protocol

## Performance & Evolution

- `src/obsidian_os/core/adaptive_fidelity.py` - Dynamic resource scaling
- `src/obsidian_os/core/evolution_pipeline.py` - Self-improvement system
- `src/obsidian_os/utils/monitoring.py` - Metrics and health tracking
- `src/obsidian_os/utils/caching.py` - Multi-tier cache system

## Configuration Management

- `src/obsidian_os/core/config.py` - System-wide configuration
- `src/obsidian_os/utils/logging.py` - Component-specific loggers

## Naming Conventions

- **Classes**: PascalCase (e.g., `SuperAIAlpha`, `BinaryFrame`)
- **Functions/Methods**: snake_case (e.g., `validate_frame`, `rotate_keys`)
- **Constants**: UPPER_SNAKE_CASE (e.g., `FRAME_SIZE`, `CONSENSUS_THRESHOLD`)
- **Files/Modules**: snake_case (e.g., `binary_frame.py`, `super_ai_alpha.py`)

## Import Structure

```python
# Standard library imports first
import asyncio
import hashlib
from typing import Dict, List, Optional

# Third-party imports second
import numpy as np
import cryptography

# Local imports last
from obsidian_os.core.config import SystemConfig
from obsidian_os.security.binary_frame import BinaryFrame
from obsidian_os.utils.logging import get_component_logger
```

## Testing Organization

- Unit tests mirror the source structure: `tests/core/`, `tests/components/`, etc.
- Integration tests in `tests/integration/` test cross-component interactions
- Security tests in `tests/security/` focus on cryptographic and consensus validation
- Performance tests in `tests/performance/` measure efficiency and resource usage
