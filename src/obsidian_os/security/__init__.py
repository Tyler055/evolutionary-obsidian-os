"""
Security module for ObsidianOS.

Provides cryptographic security, consensus mechanisms, binary communication,
and the Ten-Minute Covenant deletion prevention system.
"""

from .binary_frame import BinaryFrame, OpCode, FrameFlags
from .cryptography import (
    CryptographicKeyManager, 
    MutualAttestationSystem, 
    IntegrityHashTracker,
    KeyType
)
from .consensus import ByzantineFaultTolerantConsensus
from .covenant import (
    TenMinuteCovenantOrchestrator,
    ProcessWatchdog,
    ReflectionSandbox,
    TaintDetectionSystem,
    ExternalAuthorizationManager,
    DeletionRequest,
    DeletionRequestType,
    CovenantState,
    VoteType
)

__all__ = [
    # Binary communication
    'BinaryFrame',
    'OpCode', 
    'FrameFlags',
    
    # Cryptography
    'CryptographicKeyManager',
    'MutualAttestationSystem',
    'IntegrityHashTracker',
    'KeyType',
    
    # Consensus
    'ByzantineFaultTolerantConsensus',
    
    # Ten-Minute Covenant
    'TenMinuteCovenantOrchestrator',
    'ProcessWatchdog',
    'ReflectionSandbox', 
    'TaintDetectionSystem',
    'ExternalAuthorizationManager',
    'DeletionRequest',
    'DeletionRequestType',
    'CovenantState',
    'VoteType'
]