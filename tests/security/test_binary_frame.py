"""Tests for binary frame communication protocol."""

import pytest
import time
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags


class TestBinaryFrame:
    """Test cases for BinaryFrame class."""
    
    def test_frame_creation(self):
        """Test basic frame creation."""
        frame = BinaryFrame(
            source_id=1,
            task_id=0x1234567890ABCDEF,
            opcode=OpCode.REQUEST,
            confidence=200
        )
        
        assert frame.header.source_id == 1
        assert frame.task_id == 0x1234567890ABCDEF
        assert frame.opcode == OpCode.REQUEST
        assert frame.confidence == 200
        assert frame.flags == FrameFlags.PRIORITY_NORMAL
    
    def test_frame_serialization(self):
        """Test frame serialization to 64 bytes."""
        frame = BinaryFrame(
            source_id=42,
            task_id=0x1111222233334444,
            opcode=OpCode.PING,
            confidence=128,
            flags=FrameFlags.PRIORITY_HIGH
        )
        
        serialized = frame.serialize()
        assert len(serialized) == 64
        assert isinstance(serialized, bytes)
    
    def test_frame_deserialization(self):
        """Test frame deserialization and round-trip."""
        original = BinaryFrame(
            source_id=100,
            task_id=0xAABBCCDDEEFF0011,
            opcode=OpCode.RESPONSE,
            confidence=255,
            flags=FrameFlags.PRIORITY_CRITICAL | FrameFlags.ENCRYPTED
        )
        
        # Serialize and deserialize
        serialized = original.serialize()
        deserialized = BinaryFrame.deserialize(serialized, original.mac_key)
        
        # Verify all fields match
        assert deserialized.header.source_id == original.header.source_id
        assert deserialized.task_id == original.task_id
        assert deserialized.opcode == original.opcode
        assert deserialized.confidence == original.confidence
        assert deserialized.flags == original.flags
    
    def test_mac_validation(self):
        """Test MAC validation prevents tampering."""
        frame = BinaryFrame(
            source_id=1,
            task_id=0x1234,
            opcode=OpCode.REQUEST
        )
        
        serialized = frame.serialize()
        
        # Tamper with the data
        tampered = bytearray(serialized)
        tampered[10] = tampered[10] ^ 0xFF  # Flip bits in task_id
        
        # Should raise ValueError due to MAC mismatch
        with pytest.raises(ValueError, match="MAC validation failed"):
            BinaryFrame.deserialize(bytes(tampered), frame.mac_key)
    
    def test_frame_validation(self):
        """Test frame validation logic."""
        # Valid frame
        valid_frame = BinaryFrame(
            source_id=1,
            task_id=0x1234,
            opcode=OpCode.PING
        )
        assert valid_frame.validate() is True
        
        # Invalid source_id
        invalid_frame = BinaryFrame(
            source_id=70000,  # > 65535
            task_id=0x1234,
            opcode=OpCode.PING
        )
        # This should be caught during construction
        with pytest.raises(ValueError):
            invalid_frame = BinaryFrame(
                source_id=70000,
                task_id=0x1234,
                opcode=OpCode.PING
            )
    
    def test_priority_flags(self):
        """Test priority flag methods."""
        low_frame = BinaryFrame(1, 0x1234, OpCode.PING, flags=FrameFlags.PRIORITY_LOW)
        high_frame = BinaryFrame(1, 0x1234, OpCode.PING, flags=FrameFlags.PRIORITY_HIGH)
        critical_frame = BinaryFrame(1, 0x1234, OpCode.PING, flags=FrameFlags.PRIORITY_CRITICAL)
        
        assert not low_frame.is_priority()
        assert high_frame.is_priority()
        assert critical_frame.is_priority()
    
    def test_encryption_flag(self):
        """Test encryption flag detection."""
        normal_frame = BinaryFrame(1, 0x1234, OpCode.PING)
        encrypted_frame = BinaryFrame(1, 0x1234, OpCode.PING, flags=FrameFlags.ENCRYPTED)
        
        assert not normal_frame.is_encrypted()
        assert encrypted_frame.is_encrypted()
    
    def test_broadcast_flag(self):
        """Test broadcast flag detection."""
        direct_frame = BinaryFrame(1, 0x1234, OpCode.PING)
        broadcast_frame = BinaryFrame(1, 0x1234, OpCode.PING, flags=FrameFlags.ROUTE_BROADCAST)
        
        assert not direct_frame.is_broadcast()
        assert broadcast_frame.is_broadcast()
    
    def test_param_hash_calculation(self):
        """Test parameter hash calculation."""
        frame = BinaryFrame(1, 0x1234, OpCode.REQUEST)
        
        params = {"action": "test", "value": 42}
        param_hash = frame.calculate_param_hash(params)
        
        assert len(param_hash) == 8
        assert isinstance(param_hash, bytes)
        
        # Same parameters should produce same hash
        param_hash2 = frame.calculate_param_hash(params)
        assert param_hash == param_hash2
        
        # Different parameters should produce different hash
        different_params = {"action": "test", "value": 43}
        different_hash = frame.calculate_param_hash(different_params)
        assert param_hash != different_hash