# Ten-Minute Covenant Deletion Prevention System

## Overview

The Ten-Minute Covenant is a comprehensive deletion prevention system that protects AI components from self-destruction while enabling controlled evolution and recovery. It implements multiple layers of security and consensus mechanisms to ensure system safety.

## Components Implemented

### 1. Immutable Deletion Guard Watchdog (`ProcessWatchdog`)

**Features:**

- Intercepts system termination signals (SIGTERM, SIGINT, SIGQUIT)
- Prevents `sys.exit()` and `exit()` calls
- Cryptographic binding for deletion prevention
- Hardware-level protection mechanisms (process priority, memory locking)
- External authorization requirements

**Key Methods:**

- `activate()` - Activates deletion protection
- `deactivate()` - Deactivates protection (requires authorization)
- `get_protection_status()` - Returns current protection status

### 2. Deliberation Protocol and Reflection Sandbox (`ReflectionSandbox`)

**Features:**

- Isolated sandbox environment for alternative solution exploration
- 10-minute timer with real-time clock enforcement
- Voting aggregation system requiring unanimous non-tainted consensus
- Automatic veto mechanism for recovery votes
- Resource-limited execution (CPU, memory, time limits)

**Key Methods:**

- `create_sandbox_session()` - Creates isolated exploration environment
- `get_sandbox_results()` - Retrieves alternative solutions
- `terminate_sandbox_session()` - Cleans up sandbox resources

### 3. Taint Detection and Propagation System (`TaintDetectionSystem`)

**Features:**

- Integrity hash tracking for each AI component state
- Anomaly-based taint level calculation and updating
- Tainted component exclusion from critical voting processes
- User escalation alerts for compromised system integrity
- Taint propagation between connected components

**Key Methods:**

- `initialize_component_monitoring()` - Sets up monitoring for a component
- `update_component_metrics()` - Updates metrics and calculates taint
- `get_component_taint_level()` - Returns current taint level
- `generate_user_escalation_alert()` - Creates integrity alerts

### 4. External Authorization Manager (`ExternalAuthorizationManager`)

**Features:**

- Multi-factor authentication requirements
- Human approval workflows
- Cryptographic challenge-response authentication
- Time-limited authorization tokens
- File-based approval mechanism (for demonstration)

**Key Methods:**

- `request_authorization()` - Initiates authorization process
- `verify_authorization()` - Validates provided credentials
- `get_pending_requests()` - Lists pending authorization requests

### 5. Ten-Minute Covenant Orchestrator (`TenMinuteCovenantOrchestrator`)

**Features:**

- Coordinates all covenant subsystems
- Manages covenant sessions and voting
- Enforces 10-minute deliberation period
- Consensus-based decision making
- Session monitoring and timeout handling

**Key Methods:**

- `initialize()` - Sets up the covenant system
- `submit_component_vote()` - Records component votes
- `get_system_status()` - Returns comprehensive system status
- `get_active_sessions()` - Lists active covenant sessions

## Security Features

### Cryptographic Security

- Threshold cryptography for key management
- Mutual attestation between components
- Ephemeral key rotation
- Integrity hash verification
- Message authentication codes (MAC)

### Consensus Mechanisms

- Byzantine fault-tolerant voting
- 2/3 consensus requirements for critical decisions
- Tainted component exclusion
- Automatic veto on any recovery vote
- Unanimous agreement required for deletion

### Isolation and Sandboxing

- Process-level isolation for reflection sandbox
- Resource limits (CPU, memory, time)
- Network isolation capabilities
- Read-only filesystem access
- Secure cleanup of temporary resources

## Usage Example

```python
import asyncio
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.security.covenant import TenMinuteCovenantOrchestrator

async def setup_covenant():
    # Initialize key manager
    key_manager = CryptographicKeyManager()

    # Create covenant orchestrator
    covenant = TenMinuteCovenantOrchestrator(key_manager)

    # Define participating AI components
    components = {1001, 1002, 1003, 1004, 1005}

    # Initialize the system
    await covenant.initialize(components)

    # System is now protected against deletion
    print("Ten-Minute Covenant active - deletion protection enabled")

    return covenant

# Run the setup
covenant = asyncio.run(setup_covenant())
```

## Requirements Satisfied

This implementation satisfies the following requirements from the specification:

- **Requirement 2.1**: Immutable deletion guard prevents self-termination
- **Requirement 2.2**: 10-minute deliberation protocol with consensus voting
- **Requirement 2.3**: Reflection sandbox for alternative solution search
- **Requirement 2.4**: Unanimous non-tainted consensus required
- **Requirement 2.5**: Taint detection and component exclusion
- **Requirement 6.1**: Integrity hash tracking for component states
- **Requirement 6.3**: Anomaly-based taint calculation and propagation

## Demonstration

Run the demonstration script to see the system in action:

```bash
python src/obsidian_os/security/covenant_demo.py
```

This will show:

- System initialization
- Taint detection in action
- Deletion request handling
- Consensus voting process
- Alternative solution exploration
- Protection status monitoring

## Files Created

- `covenant.py` - Main implementation (2000+ lines)
- `covenant_demo.py` - Demonstration script
- `__init__.py` - Module exports
- `README.md` - This documentation

The Ten-Minute Covenant system provides robust protection against AI self-destruction while maintaining the flexibility needed for controlled evolution and recovery operations.
