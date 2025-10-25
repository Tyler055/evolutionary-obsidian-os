"""
Binary communication protocol for ObsidianOS.

Implements a 64-byte fixed format frame structure for secure inter-component
communication with MAC validation and routing capabilities.
"""

import struct
import time
import hashlib
import hmac
import secrets
from typing import Optional, Dict, Any, Tuple
from enum import IntEnum
from dataclasses import dataclass

from obsidian_os.core.config import get_config
from obsidian_os.utils.logging import get_component_logger


class OpCode(IntEnum):
    """Operation codes for binary frames."""
    PING = 0x0001
    PONG = 0x0002
    REQUEST = 0x0010
    RESPONSE = 0x0011
    ERROR = 0x0020
    CONSENSUS_VOTE = 0x0030
    CONSENSUS_RESULT = 0x0031
    TAINT_ALERT = 0x0040
    SHUTDOWN = 0x00FF


class FrameFlags(IntEnum):
    """Frame flag bits."""
    PRIORITY_LOW = 0x00
    PRIORITY_NORMAL = 0x01
    PRIORITY_HIGH = 0x02
    PRIORITY_CRITICAL = 0x03
    ENCRYPTED = 0x04
    ROUTE_DIRECT = 0x08
    ROUTE_BROADCAST = 0x10


@dataclass
class FrameHeader:
    """Binary frame header structure."""
    version: int
    timestamp: int
    source_id: int
    
    def pack(self) -> bytes:
        """Pack header into 8 bytes."""
        return struct.pack('>BBH I', 
                          self.version, 
                          0,  # reserved byte
                          self.source_id & 0xFFFF,
                          self.timestamp & 0xFFFFFFFF)
    
    @classmethod
    def unpack(cls, data: bytes) -> 'FrameHeader':
        """Unpack header from 8 bytes."""
        if len(data) != 8:
            raise ValueError(f"Header must be 8 bytes, got {len(data)}")
        
        version, _, source_id, timestamp = struct.unpack('>BBH I', data)
        return cls(version=version, timestamp=timestamp, source_id=source_id)


class BinaryFrame:
    """
    64-byte binary communication frame for ObsidianOS.
    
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
    """
    
    FRAME_SIZE = 64
    HEADER_SIZE = 8
    TASK_ID_SIZE = 8
    OPCODE_SIZE = 2
    PARAM_HASH_SIZE = 8
    CONFIDENCE_SIZE = 1
    FLAGS_SIZE = 1
    MAC_SIZE = 32
    PADDING_SIZE = 4
    
    def __init__(self, 
                 source_id: int,
                 task_id: int,
                 opcode: OpCode,
                 param_hash: bytes = b'\x00' * 8,
                 confidence: int = 255,
                 flags: int = FrameFlags.PRIORITY_NORMAL,
                 mac_key: Optional[bytes] = None):
        """
        Initialize a binary frame.
        
        Args:
            source_id: Component identifier (0-65535)
            task_id: Unique operation identifier
            opcode: Operation code
            param_hash: 8-byte hash of parameters
            confidence: Confidence score (0-255)
            flags: Frame flags
            mac_key: Key for MAC generation (if None, uses default)
        """
        self.logger = get_component_logger("binary_frame")
        
        # Validate inputs
        if not (0 <= source_id <= 0xFFFF):
            raise ValueError(f"source_id must be 0-65535, got {source_id}")
        if not (0 <= confidence <= 255):
            raise ValueError(f"confidence must be 0-255, got {confidence}")
        if len(param_hash) != self.PARAM_HASH_SIZE:
            raise ValueError(f"param_hash must be {self.PARAM_HASH_SIZE} bytes")
        
        # Frame components
        self.header = FrameHeader(
            version=1,
            timestamp=int(time.time()) & 0xFFFFFFFF,
            source_id=source_id
        )
        self.task_id = task_id & 0xFFFFFFFFFFFFFFFF  # 8 bytes
        self.opcode = opcode
        self.param_hash = param_hash
        self.confidence = confidence
        self.flags = flags
        self.mac_key = mac_key or self._get_default_mac_key()
        self.mac = b'\x00' * self.MAC_SIZE  # Will be calculated during serialization
    
    def _get_default_mac_key(self) -> bytes:
        """Get default MAC key (in production, this would come from key management)."""
        # This is a placeholder - in production, keys would come from secure key management
        return hashlib.sha256(b"obsidian_os_default_key").digest()
    
    def calculate_param_hash(self, params: Dict[str, Any]) -> bytes:
        """Calculate hash of parameters dictionary."""
        # Sort parameters for consistent hashing
        param_str = str(sorted(params.items())).encode('utf-8')
        return hashlib.sha256(param_str).digest()[:self.PARAM_HASH_SIZE]
    
    def _calculate_mac(self, frame_data: bytes) -> bytes:
        """Calculate MAC for frame data (excluding MAC field)."""
        # MAC is calculated over everything except the MAC field itself
        mac_start = (self.HEADER_SIZE + self.TASK_ID_SIZE + self.OPCODE_SIZE + 
                    self.PARAM_HASH_SIZE + self.CONFIDENCE_SIZE + self.FLAGS_SIZE)
        
        data_to_mac = frame_data[:mac_start]
        return hmac.new(self.mac_key, data_to_mac, hashlib.sha256).digest()
    
    def serialize(self) -> bytes:
        """Serialize frame to 64-byte binary format."""
        # Pack all components except MAC
        frame_data = bytearray(self.FRAME_SIZE)
        offset = 0
        
        # Header (8 bytes)
        frame_data[offset:offset + self.HEADER_SIZE] = self.header.pack()
        offset += self.HEADER_SIZE
        
        # Task ID (8 bytes)
        frame_data[offset:offset + self.TASK_ID_SIZE] = struct.pack('>Q', self.task_id)
        offset += self.TASK_ID_SIZE
        
        # Opcode (2 bytes)
        frame_data[offset:offset + self.OPCODE_SIZE] = struct.pack('>H', self.opcode)
        offset += self.OPCODE_SIZE
        
        # Parameter hash (8 bytes)
        frame_data[offset:offset + self.PARAM_HASH_SIZE] = self.param_hash
        offset += self.PARAM_HASH_SIZE
        
        # Confidence (1 byte)
        frame_data[offset] = self.confidence
        offset += self.CONFIDENCE_SIZE
        
        # Flags (1 byte)
        frame_data[offset] = self.flags
        offset += self.FLAGS_SIZE
        
        # Calculate and insert MAC (32 bytes)
        mac = self._calculate_mac(bytes(frame_data))
        frame_data[offset:offset + self.MAC_SIZE] = mac
        offset += self.MAC_SIZE
        
        # Padding (4 bytes) - already zero-filled
        
        self.mac = mac
        return bytes(frame_data)
    
    @classmethod
    def deserialize(cls, data: bytes, mac_key: Optional[bytes] = None) -> 'BinaryFrame':
        """
        Deserialize 64-byte binary data into a BinaryFrame.
        
        Args:
            data: 64-byte frame data
            mac_key: Key for MAC validation
            
        Returns:
            BinaryFrame instance
            
        Raises:
            ValueError: If frame format is invalid or MAC validation fails
        """
        if len(data) != cls.FRAME_SIZE:
            raise ValueError(f"Frame must be {cls.FRAME_SIZE} bytes, got {len(data)}")
        
        offset = 0
        
        # Parse header (8 bytes)
        header = FrameHeader.unpack(data[offset:offset + cls.HEADER_SIZE])
        offset += cls.HEADER_SIZE
        
        # Parse task ID (8 bytes)
        task_id = struct.unpack('>Q', data[offset:offset + cls.TASK_ID_SIZE])[0]
        offset += cls.TASK_ID_SIZE
        
        # Parse opcode (2 bytes)
        opcode = OpCode(struct.unpack('>H', data[offset:offset + cls.OPCODE_SIZE])[0])
        offset += cls.OPCODE_SIZE
        
        # Parse parameter hash (8 bytes)
        param_hash = data[offset:offset + cls.PARAM_HASH_SIZE]
        offset += cls.PARAM_HASH_SIZE
        
        # Parse confidence (1 byte)
        confidence = data[offset]
        offset += cls.CONFIDENCE_SIZE
        
        # Parse flags (1 byte)
        flags = data[offset]
        offset += cls.FLAGS_SIZE
        
        # Extract MAC (32 bytes)
        received_mac = data[offset:offset + cls.MAC_SIZE]
        
        # Create frame instance
        frame = cls(
            source_id=header.source_id,
            task_id=task_id,
            opcode=opcode,
            param_hash=param_hash,
            confidence=confidence,
            flags=flags,
            mac_key=mac_key
        )
        frame.header = header
        
        # Validate MAC
        expected_mac = frame._calculate_mac(data)
        if not hmac.compare_digest(received_mac, expected_mac):
            raise ValueError("MAC validation failed - frame may be corrupted or tampered")
        
        frame.mac = received_mac
        return frame
    
    def validate(self) -> bool:
        """
        Validate frame integrity and format.
        
        Returns:
            True if frame is valid, False otherwise
        """
        try:
            # Check basic format constraints
            if not (0 <= self.header.source_id <= 0xFFFF):
                return False
            if not (0 <= self.confidence <= 255):
                return False
            if len(self.param_hash) != self.PARAM_HASH_SIZE:
                return False
            
            # Validate opcode
            if self.opcode not in OpCode:
                return False
            
            # Check timestamp is reasonable (within last 24 hours or future 1 hour)
            current_time = int(time.time())
            if not (current_time - 86400 <= self.header.timestamp <= current_time + 3600):
                self.logger.warning(f"Frame timestamp out of range: {self.header.timestamp}")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Frame validation error: {e}")
            return False
    
    def is_priority(self) -> bool:
        """Check if frame has high or critical priority."""
        priority = self.flags & 0x03
        return priority >= FrameFlags.PRIORITY_HIGH
    
    def is_encrypted(self) -> bool:
        """Check if frame is marked as encrypted."""
        return bool(self.flags & FrameFlags.ENCRYPTED)
    
    def is_broadcast(self) -> bool:
        """Check if frame should be broadcast."""
        return bool(self.flags & FrameFlags.ROUTE_BROADCAST)
    
    def __str__(self) -> str:
        """String representation of frame."""
        return (f"BinaryFrame(src={self.header.source_id}, "
                f"task={self.task_id:016x}, op={self.opcode.name}, "
                f"conf={self.confidence}, flags=0x{self.flags:02x})")
    
    def __repr__(self) -> str:
        """Detailed representation of frame."""
        return (f"BinaryFrame(source_id={self.header.source_id}, "
                f"task_id=0x{self.task_id:016x}, opcode={self.opcode}, "
                f"confidence={self.confidence}, flags=0x{self.flags:02x}, "
                f"timestamp={self.header.timestamp})")