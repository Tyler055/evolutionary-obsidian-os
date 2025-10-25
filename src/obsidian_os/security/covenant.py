"""
Ten-Minute Covenant deletion prevention system for ObsidianOS.

Implements immutable deletion guard, deliberation protocol, reflection sandbox,
and taint detection to prevent AI self-destruction while enabling controlled evolution.
"""

import os
import sys
import time
import signal
import threading
import asyncio
import hashlib
import hmac
import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Dict, List, Optional, Any, Callable, Set, Tuple
from concurrent.futures import ThreadPoolExecutor
import subprocess

from obsidian_os.core.config import get_config
from obsidian_os.security.cryptography import CryptographicKeyManager, KeyType
from obsidian_os.utils.logging import get_component_logger


class DeletionRequestType(Enum):
    """Types of deletion requests."""
    SELF_TERMINATION = "self_termination"
    COMPONENT_REMOVAL = "component_removal"
    SYSTEM_SHUTDOWN = "system_shutdown"
    EMERGENCY_STOP = "emergency_stop"


class CovenantState(Enum):
    """States of the Ten-Minute Covenant protocol."""
    INACTIVE = "inactive"
    DELIBERATION = "deliberation"
    VOTING = "voting"
    AWAITING_AUTHORIZATION = "awaiting_authorization"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"


class VoteType(Enum):
    """Types of votes in the covenant protocol."""
    PROCEED_WITH_DELETION = "proceed"
    FIND_ALTERNATIVE = "alternative"
    VETO_DELETION = "veto"
    ABSTAIN = "abstain"


@dataclass
class DeletionRequest:
    """Represents a request for system or component deletion."""
    request_id: str
    request_type: DeletionRequestType
    requesting_component_id: int
    target_component_id: Optional[int]
    reason: str
    timestamp: float
    urgency_level: int  # 1-10, 10 being most urgent
    alternative_solutions_required: bool = True
    
    def __post_init__(self):
        """Validate deletion request parameters."""
        if self.urgency_level < 1 or self.urgency_level > 10:
            raise ValueError("Urgency level must be between 1 and 10")
        
        if not self.reason.strip():
            raise ValueError("Deletion reason cannot be empty")


@dataclass
class AlternativeSolution:
    """Represents an alternative solution to deletion."""
    solution_id: str
    proposing_component_id: int
    description: str
    implementation_steps: List[str]
    estimated_effectiveness: float  # 0.0 to 1.0
    resource_requirements: Dict[str, Any]
    risks: List[str]
    timestamp: float


@dataclass
class CovenantVote:
    """Represents a vote in the covenant protocol."""
    component_id: int
    vote_type: VoteType
    reasoning: str
    alternative_solution_id: Optional[str]
    confidence: float  # 0.0 to 1.0
    timestamp: float
    is_tainted: bool = False


@dataclass
class CovenantSession:
    """Represents an active Ten-Minute Covenant session."""
    session_id: str
    deletion_request: DeletionRequest
    state: CovenantState
    start_time: float
    deliberation_end_time: float
    voting_end_time: Optional[float]
    
    # Participants and votes
    participating_components: Set[int]
    tainted_components: Set[int]
    votes: Dict[int, CovenantVote] = field(default_factory=dict)
    alternative_solutions: List[AlternativeSolution] = field(default_factory=list)
    
    # Authorization
    external_authorization_required: bool = True
    authorization_token: Optional[str] = None
    authorized_by: Optional[str] = None
    
    # Results
    consensus_reached: bool = False
    final_decision: Optional[VoteType] = None
    execution_approved: bool = False
    
    def is_expired(self) -> bool:
        """Check if the covenant session has expired."""
        current_time = time.time()
        return current_time > self.voting_end_time if self.voting_end_time else False
    
    def get_non_tainted_votes(self) -> Dict[int, CovenantVote]:
        """Get votes from non-tainted components only."""
        return {
            comp_id: vote for comp_id, vote in self.votes.items()
            if comp_id not in self.tainted_components and not vote.is_tainted
        }
    
    def calculate_consensus(self) -> Tuple[bool, Optional[VoteType]]:
        """Calculate if consensus has been reached."""
        valid_votes = self.get_non_tainted_votes()
        
        if not valid_votes:
            return False, None
        
        # Count votes by type
        vote_counts = {}
        for vote in valid_votes.values():
            vote_type = vote.vote_type
            vote_counts[vote_type] = vote_counts.get(vote_type, 0) + 1
        
        total_valid_votes = len(valid_votes)
        
        # Check for unanimous consensus (required for deletion)
        if VoteType.PROCEED_WITH_DELETION in vote_counts:
            if vote_counts[VoteType.PROCEED_WITH_DELETION] == total_valid_votes:
                return True, VoteType.PROCEED_WITH_DELETION
        
        # Check for veto (any veto blocks deletion)
        if VoteType.VETO_DELETION in vote_counts:
            return True, VoteType.VETO_DELETION
        
        # Check for alternative solution consensus
        if VoteType.FIND_ALTERNATIVE in vote_counts:
            if vote_counts[VoteType.FIND_ALTERNATIVE] >= total_valid_votes * 0.67:
                return True, VoteType.FIND_ALTERNATIVE
        
        return False, None


class ProcessWatchdog:
    """
    Immutable deletion guard that prevents self-termination.
    
    Intercepts system calls and signals that could terminate the process,
    redirecting them through the Ten-Minute Covenant protocol.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the process watchdog.
        
        Args:
            key_manager: Cryptographic key manager for secure operations
        """
        self.logger = get_component_logger("process_watchdog")
        self.key_manager = key_manager
        
        # Watchdog state
        self._is_active = False
        self._protected_pid = os.getpid()
        self._original_handlers: Dict[int, Any] = {}
        self._covenant_callback: Optional[Callable] = None
        
        # Cryptographic binding
        self._binding_key_id: Optional[str] = None
        self._integrity_token: Optional[bytes] = None
        
        # Hardware-level protection (where available)
        self._hardware_protection_enabled = False
        
        # Initialize cryptographic binding
        self._initialize_cryptographic_binding()
    
    def _initialize_cryptographic_binding(self) -> None:
        """Initialize cryptographic binding for deletion prevention."""
        try:
            # Generate binding key
            self._binding_key_id = self.key_manager.generate_key(
                KeyType.INTEGRITY,
                component_id=self._protected_pid,
                lifetime=None,  # Permanent key
                max_usage=None  # Unlimited usage
            )
            
            # Generate integrity token
            binding_key = self.key_manager.get_key(self._binding_key_id)
            if binding_key:
                # Use getuid() on Unix-like systems, fallback to getpid() on Windows
                user_id = os.getuid() if hasattr(os, 'getuid') else os.getpid()
                process_data = f"{self._protected_pid}:{time.time()}:{user_id}".encode()
                self._integrity_token = hmac.new(
                    binding_key.key_data,
                    process_data,
                    hashlib.sha256
                ).digest()
            
            self.logger.info(f"Cryptographic binding initialized for PID {self._protected_pid}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize cryptographic binding: {e}")
            raise
    
    def activate(self, covenant_callback: Callable[[DeletionRequest], bool]) -> bool:
        """
        Activate the deletion guard watchdog.
        
        Args:
            covenant_callback: Callback function to invoke covenant protocol
            
        Returns:
            True if activation successful, False otherwise
        """
        try:
            if self._is_active:
                self.logger.warning("Watchdog is already active")
                return True
            
            self._covenant_callback = covenant_callback
            
            # Install signal handlers for termination signals
            self._install_signal_handlers()
            
            # Enable hardware-level protection if available
            self._enable_hardware_protection()
            
            # Install exit hooks
            self._install_exit_hooks()
            
            self._is_active = True
            self.logger.info("Deletion guard watchdog activated")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to activate watchdog: {e}")
            return False
    
    def deactivate(self, authorization_token: Optional[str] = None) -> bool:
        """
        Deactivate the deletion guard (requires authorization).
        
        Args:
            authorization_token: External authorization token
            
        Returns:
            True if deactivation successful, False otherwise
        """
        try:
            if not self._is_active:
                return True
            
            # Verify authorization
            if not self._verify_deactivation_authorization(authorization_token):
                self.logger.error("Unauthorized deactivation attempt")
                return False
            
            # Restore original signal handlers
            self._restore_signal_handlers()
            
            # Disable hardware protection
            self._disable_hardware_protection()
            
            # Remove exit hooks
            self._remove_exit_hooks()
            
            self._is_active = False
            self.logger.info("Deletion guard watchdog deactivated")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to deactivate watchdog: {e}")
            return False
    
    def _install_signal_handlers(self) -> None:
        """Install signal handlers to intercept termination signals."""
        termination_signals = [
            signal.SIGTERM,
            signal.SIGINT,
        ]
        
        # Add SIGQUIT if available (Unix-like systems)
        if hasattr(signal, 'SIGQUIT'):
            termination_signals.append(signal.SIGQUIT)
        
        # Add SIGKILL handler if available (Unix-like systems)
        if hasattr(signal, 'SIGKILL'):
            # Note: SIGKILL cannot be caught, but we log the attempt
            pass
        
        for sig in termination_signals:
            try:
                # Store original handler
                original_handler = signal.signal(sig, self._handle_termination_signal)
                self._original_handlers[sig] = original_handler
                self.logger.debug(f"Installed handler for signal {sig}")
            except (OSError, ValueError) as e:
                self.logger.warning(f"Could not install handler for signal {sig}: {e}")
    
    def _restore_signal_handlers(self) -> None:
        """Restore original signal handlers."""
        for sig, original_handler in self._original_handlers.items():
            try:
                signal.signal(sig, original_handler)
                self.logger.debug(f"Restored handler for signal {sig}")
            except (OSError, ValueError) as e:
                self.logger.warning(f"Could not restore handler for signal {sig}: {e}")
        
        self._original_handlers.clear()
    
    def _handle_termination_signal(self, signum: int, frame) -> None:
        """Handle intercepted termination signals."""
        self.logger.warning(f"Intercepted termination signal {signum}")
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id=secrets.token_hex(16),
            request_type=DeletionRequestType.SELF_TERMINATION,
            requesting_component_id=self._protected_pid,
            target_component_id=None,
            reason=f"Process termination signal {signum} received",
            timestamp=time.time(),
            urgency_level=8  # High urgency for signals
        )
        
        # Invoke covenant protocol
        if self._covenant_callback:
            try:
                approved = self._covenant_callback(deletion_request)
                if approved:
                    self.logger.info("Termination approved by covenant protocol")
                    # Restore original handler and re-raise signal
                    if signum in self._original_handlers:
                        original_handler = self._original_handlers[signum]
                        signal.signal(signum, original_handler)
                        os.kill(os.getpid(), signum)
                else:
                    self.logger.info("Termination denied by covenant protocol")
            except Exception as e:
                self.logger.error(f"Covenant protocol failed: {e}")
        else:
            self.logger.error("No covenant callback available - blocking termination")
    
    def _install_exit_hooks(self) -> None:
        """Install hooks to intercept exit() calls."""
        import atexit
        
        # Register exit handler
        atexit.register(self._handle_exit_attempt)
        
        # Monkey-patch sys.exit (basic protection)
        self._original_exit = sys.exit
        sys.exit = self._handle_sys_exit
        
        self.logger.debug("Exit hooks installed")
    
    def _remove_exit_hooks(self) -> None:
        """Remove exit hooks."""
        # Restore original sys.exit
        if hasattr(self, '_original_exit'):
            sys.exit = self._original_exit
        
        self.logger.debug("Exit hooks removed")
    
    def _handle_exit_attempt(self) -> None:
        """Handle process exit attempts."""
        self.logger.warning("Process exit attempt detected")
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id=secrets.token_hex(16),
            request_type=DeletionRequestType.SELF_TERMINATION,
            requesting_component_id=self._protected_pid,
            target_component_id=None,
            reason="Process exit() called",
            timestamp=time.time(),
            urgency_level=7
        )
        
        # Invoke covenant protocol (non-blocking for exit handler)
        if self._covenant_callback:
            try:
                # Note: This is called during exit, so we can't block
                # Log the attempt and let normal exit proceed if authorized
                self.logger.info("Exit attempt logged - covenant protocol should handle")
            except Exception as e:
                self.logger.error(f"Exit handler error: {e}")
    
    def _handle_sys_exit(self, code: int = 0) -> None:
        """Handle sys.exit() calls."""
        self.logger.warning(f"sys.exit({code}) intercepted")
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id=secrets.token_hex(16),
            request_type=DeletionRequestType.SELF_TERMINATION,
            requesting_component_id=self._protected_pid,
            target_component_id=None,
            reason=f"sys.exit({code}) called",
            timestamp=time.time(),
            urgency_level=6
        )
        
        # Invoke covenant protocol
        if self._covenant_callback:
            try:
                approved = self._covenant_callback(deletion_request)
                if approved:
                    self.logger.info("Exit approved by covenant protocol")
                    self._original_exit(code)
                else:
                    self.logger.info("Exit denied by covenant protocol")
                    return  # Block the exit
            except Exception as e:
                self.logger.error(f"Covenant protocol failed: {e}")
                return  # Block the exit on error
        else:
            self.logger.error("No covenant callback - blocking exit")
            return
    
    def _enable_hardware_protection(self) -> None:
        """Enable hardware-level protection mechanisms where possible."""
        try:
            # Check for available hardware protection features
            
            # 1. Process priority protection (Unix-like systems)
            if hasattr(os, 'setpriority'):
                try:
                    # Set high priority to make termination harder
                    os.setpriority(os.PRIO_PROCESS, 0, -10)
                    self.logger.debug("Set high process priority")
                except PermissionError:
                    self.logger.debug("Could not set high priority - insufficient permissions")
            
            # 2. Memory locking (prevent swapping)
            if hasattr(os, 'mlockall'):
                try:
                    # Lock all memory pages
                    os.mlockall(os.MCL_CURRENT | os.MCL_FUTURE)
                    self.logger.debug("Locked process memory")
                except (OSError, PermissionError):
                    self.logger.debug("Could not lock memory - insufficient permissions")
            
            # 3. Core dump prevention
            if hasattr(os, 'setrlimit'):
                try:
                    import resource
                    # Prevent core dumps
                    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                    self.logger.debug("Disabled core dumps")
                except (OSError, ValueError):
                    self.logger.debug("Could not disable core dumps")
            
            self._hardware_protection_enabled = True
            self.logger.info("Hardware-level protection enabled")
            
        except Exception as e:
            self.logger.warning(f"Hardware protection setup failed: {e}")
    
    def _disable_hardware_protection(self) -> None:
        """Disable hardware-level protection mechanisms."""
        try:
            # Restore normal priority
            if hasattr(os, 'setpriority'):
                try:
                    os.setpriority(os.PRIO_PROCESS, 0, 0)
                except (OSError, PermissionError):
                    pass
            
            # Unlock memory
            if hasattr(os, 'munlockall'):
                try:
                    os.munlockall()
                except OSError:
                    pass
            
            self._hardware_protection_enabled = False
            self.logger.info("Hardware-level protection disabled")
            
        except Exception as e:
            self.logger.warning(f"Hardware protection cleanup failed: {e}")
    
    def _verify_deactivation_authorization(self, authorization_token: Optional[str]) -> bool:
        """
        Verify authorization for watchdog deactivation.
        
        Args:
            authorization_token: External authorization token
            
        Returns:
            True if authorized, False otherwise
        """
        if not authorization_token:
            return False
        
        try:
            # Verify token against cryptographic binding
            if not self._binding_key_id or not self._integrity_token:
                return False
            
            binding_key = self.key_manager.get_key(self._binding_key_id)
            if not binding_key:
                return False
            
            # Compute expected token
            token_data = f"{authorization_token}:{self._protected_pid}".encode()
            expected_token = hmac.new(
                binding_key.key_data,
                token_data,
                hashlib.sha256
            ).digest()
            
            # Compare with stored integrity token
            return hmac.compare_digest(expected_token, self._integrity_token)
            
        except Exception as e:
            self.logger.error(f"Authorization verification failed: {e}")
            return False
    
    def get_protection_status(self) -> Dict[str, Any]:
        """Get current protection status."""
        return {
            'is_active': self._is_active,
            'protected_pid': self._protected_pid,
            'hardware_protection_enabled': self._hardware_protection_enabled,
            'signal_handlers_installed': len(self._original_handlers),
            'cryptographic_binding_active': self._binding_key_id is not None,
            'integrity_token_present': self._integrity_token is not None
        }


class ExternalAuthorizationManager:
    """
    Manages external authorization requirements for deletion approval.
    
    Provides multiple authorization mechanisms including human approval,
    cryptographic tokens, and hardware security modules.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the authorization manager.
        
        Args:
            key_manager: Cryptographic key manager
        """
        self.logger = get_component_logger("external_authorization")
        self.key_manager = key_manager
        
        # Authorization state
        self._pending_requests: Dict[str, DeletionRequest] = {}
        self._authorization_keys: Dict[str, str] = {}  # request_id -> key_id
        
        # Authorization methods
        self._human_approval_required = True
        self._cryptographic_approval_required = True
        self._multi_factor_required = True
        
        # Timeout settings
        self._authorization_timeout = 3600  # 1 hour
    
    def request_authorization(self, deletion_request: DeletionRequest) -> str:
        """
        Request external authorization for a deletion.
        
        Args:
            deletion_request: The deletion request requiring authorization
            
        Returns:
            Authorization request ID
        """
        request_id = secrets.token_hex(16)
        
        # Store pending request
        self._pending_requests[request_id] = deletion_request
        
        # Generate authorization key
        auth_key_id = self.key_manager.generate_key(
            KeyType.ATTESTATION,
            component_id=deletion_request.requesting_component_id,
            lifetime=self._authorization_timeout
        )
        self._authorization_keys[request_id] = auth_key_id
        
        self.logger.info(f"Authorization requested for deletion: {request_id}")
        
        # Trigger authorization mechanisms
        self._trigger_human_approval(request_id, deletion_request)
        self._trigger_cryptographic_challenge(request_id, deletion_request)
        
        return request_id
    
    def verify_authorization(self, 
                           request_id: str, 
                           authorization_data: Dict[str, Any]) -> bool:
        """
        Verify provided authorization for a deletion request.
        
        Args:
            request_id: Authorization request ID
            authorization_data: Authorization credentials and proofs
            
        Returns:
            True if authorization is valid, False otherwise
        """
        try:
            if request_id not in self._pending_requests:
                self.logger.error(f"Unknown authorization request: {request_id}")
                return False
            
            deletion_request = self._pending_requests[request_id]
            
            # Check if request has expired
            if time.time() - deletion_request.timestamp > self._authorization_timeout:
                self.logger.error(f"Authorization request expired: {request_id}")
                self._cleanup_request(request_id)
                return False
            
            # Verify human approval
            if self._human_approval_required:
                if not self._verify_human_approval(request_id, authorization_data):
                    return False
            
            # Verify cryptographic approval
            if self._cryptographic_approval_required:
                if not self._verify_cryptographic_approval(request_id, authorization_data):
                    return False
            
            # Verify multi-factor authentication
            if self._multi_factor_required:
                if not self._verify_multi_factor_auth(request_id, authorization_data):
                    return False
            
            self.logger.info(f"Authorization verified for request: {request_id}")
            self._cleanup_request(request_id)
            return True
            
        except Exception as e:
            self.logger.error(f"Authorization verification failed: {e}")
            return False
    
    def _trigger_human_approval(self, request_id: str, deletion_request: DeletionRequest) -> None:
        """Trigger human approval process."""
        # In a real implementation, this would:
        # 1. Send notifications to authorized personnel
        # 2. Create approval interface/dashboard
        # 3. Log the request for audit
        
        self.logger.warning(f"HUMAN APPROVAL REQUIRED for deletion request {request_id}")
        self.logger.warning(f"Request type: {deletion_request.request_type.value}")
        self.logger.warning(f"Reason: {deletion_request.reason}")
        self.logger.warning(f"Urgency: {deletion_request.urgency_level}/10")
        
        # For demonstration, we'll create a simple file-based approval mechanism
        approval_file = f"/tmp/obsidian_approval_{request_id}.txt"
        try:
            with open(approval_file, 'w') as f:
                f.write(f"Deletion Request: {request_id}\n")
                f.write(f"Type: {deletion_request.request_type.value}\n")
                f.write(f"Reason: {deletion_request.reason}\n")
                f.write(f"Urgency: {deletion_request.urgency_level}/10\n")
                f.write(f"Timestamp: {deletion_request.timestamp}\n")
                f.write("\nTo approve, add line: APPROVED=<your_name>\n")
            
            self.logger.info(f"Human approval file created: {approval_file}")
        except Exception as e:
            self.logger.error(f"Could not create approval file: {e}")
    
    def _trigger_cryptographic_challenge(self, request_id: str, deletion_request: DeletionRequest) -> None:
        """Trigger cryptographic challenge process."""
        try:
            auth_key_id = self._authorization_keys[request_id]
            auth_key = self.key_manager.get_key(auth_key_id)
            
            if auth_key:
                # Generate challenge
                challenge_data = f"{request_id}:{deletion_request.timestamp}:{deletion_request.reason}"
                challenge_hash = hashlib.sha256(challenge_data.encode()).hexdigest()
                
                self.logger.info(f"Cryptographic challenge for {request_id}: {challenge_hash[:16]}...")
                
                # In a real implementation, this would be sent to authorized key holders
                
        except Exception as e:
            self.logger.error(f"Cryptographic challenge failed: {e}")
    
    def _verify_human_approval(self, request_id: str, authorization_data: Dict[str, Any]) -> bool:
        """Verify human approval."""
        try:
            # Check for approval in authorization data
            human_approval = authorization_data.get('human_approval')
            if not human_approval:
                return False
            
            approver_name = human_approval.get('approver_name')
            approval_signature = human_approval.get('signature')
            
            if not approver_name or not approval_signature:
                return False
            
            # In a real implementation, verify the approver's identity and signature
            # For now, we'll check the file-based approval
            approval_file = f"/tmp/obsidian_approval_{request_id}.txt"
            try:
                with open(approval_file, 'r') as f:
                    content = f.read()
                    if f"APPROVED={approver_name}" in content:
                        self.logger.info(f"Human approval verified by {approver_name}")
                        return True
            except FileNotFoundError:
                pass
            
            return False
            
        except Exception as e:
            self.logger.error(f"Human approval verification failed: {e}")
            return False
    
    def _verify_cryptographic_approval(self, request_id: str, authorization_data: Dict[str, Any]) -> bool:
        """Verify cryptographic approval."""
        try:
            crypto_approval = authorization_data.get('cryptographic_approval')
            if not crypto_approval:
                return False
            
            challenge_response = crypto_approval.get('challenge_response')
            signature = crypto_approval.get('signature')
            
            if not challenge_response or not signature:
                return False
            
            # Verify challenge response
            auth_key_id = self._authorization_keys[request_id]
            auth_key = self.key_manager.get_key(auth_key_id)
            
            if not auth_key:
                return False
            
            # Compute expected response
            deletion_request = self._pending_requests[request_id]
            challenge_data = f"{request_id}:{deletion_request.timestamp}:{deletion_request.reason}"
            expected_response = hmac.new(
                auth_key.key_data,
                challenge_data.encode(),
                hashlib.sha256
            ).hexdigest()
            
            if challenge_response == expected_response:
                self.logger.info("Cryptographic approval verified")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Cryptographic approval verification failed: {e}")
            return False
    
    def _verify_multi_factor_auth(self, request_id: str, authorization_data: Dict[str, Any]) -> bool:
        """Verify multi-factor authentication."""
        try:
            mfa_data = authorization_data.get('multi_factor_auth')
            if not mfa_data:
                return False
            
            # Check for multiple authentication factors
            factors_present = 0
            
            # Factor 1: Time-based token
            if 'totp_token' in mfa_data:
                # In a real implementation, verify TOTP token
                factors_present += 1
            
            # Factor 2: Hardware token
            if 'hardware_token' in mfa_data:
                # In a real implementation, verify hardware token
                factors_present += 1
            
            # Factor 3: Biometric verification
            if 'biometric_hash' in mfa_data:
                # In a real implementation, verify biometric data
                factors_present += 1
            
            # Require at least 2 factors
            if factors_present >= 2:
                self.logger.info(f"Multi-factor authentication verified ({factors_present} factors)")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Multi-factor authentication verification failed: {e}")
            return False
    
    def _cleanup_request(self, request_id: str) -> None:
        """Clean up completed or expired authorization request."""
        if request_id in self._pending_requests:
            del self._pending_requests[request_id]
        
        if request_id in self._authorization_keys:
            del self._authorization_keys[request_id]
        
        # Clean up approval file
        approval_file = f"/tmp/obsidian_approval_{request_id}.txt"
        try:
            os.remove(approval_file)
        except FileNotFoundError:
            pass
        except Exception as e:
            self.logger.warning(f"Could not clean up approval file: {e}")
    
    def get_pending_requests(self) -> List[Dict[str, Any]]:
        """Get list of pending authorization requests."""
        pending = []
        current_time = time.time()
        
        for request_id, deletion_request in self._pending_requests.items():
            time_remaining = self._authorization_timeout - (current_time - deletion_request.timestamp)
            
            pending.append({
                'request_id': request_id,
                'request_type': deletion_request.request_type.value,
                'reason': deletion_request.reason,
                'urgency_level': deletion_request.urgency_level,
                'time_remaining': max(0, time_remaining),
                'requesting_component': deletion_request.requesting_component_id
            })
        
        return pending


class ReflectionSandbox:
    """
    Isolated sandbox environment for AI alternative solution search.
    
    Provides a secure, isolated environment where AI components can explore
    alternative solutions to deletion requests during the covenant protocol.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the reflection sandbox.
        
        Args:
            key_manager: Cryptographic key manager for secure operations
        """
        self.logger = get_component_logger("reflection_sandbox")
        self.key_manager = key_manager
        
        # Sandbox state
        self._active_sessions: Dict[str, Dict[str, Any]] = {}
        self._sandbox_processes: Dict[str, subprocess.Popen] = {}
        
        # Security settings
        self._max_execution_time = 300  # 5 minutes max per sandbox session
        self._memory_limit = 512 * 1024 * 1024  # 512MB memory limit
        self._cpu_limit = 50  # 50% CPU limit
        
        # Isolation settings
        self._network_isolation = True
        self._filesystem_isolation = True
        self._read_only_mode = True
    
    def create_sandbox_session(self, 
                              session_id: str, 
                              deletion_request: DeletionRequest,
                              participating_components: Set[int]) -> bool:
        """
        Create a new sandbox session for alternative solution exploration.
        
        Args:
            session_id: Unique session identifier
            deletion_request: The deletion request to find alternatives for
            participating_components: Components that will participate
            
        Returns:
            True if session created successfully, False otherwise
        """
        try:
            if session_id in self._active_sessions:
                self.logger.error(f"Sandbox session {session_id} already exists")
                return False
            
            # Create sandbox environment
            sandbox_config = {
                'session_id': session_id,
                'deletion_request': deletion_request,
                'participating_components': participating_components,
                'start_time': time.time(),
                'solutions_found': [],
                'component_states': {},
                'execution_logs': []
            }
            
            # Initialize isolated environment
            if not self._initialize_sandbox_environment(session_id, sandbox_config):
                return False
            
            self._active_sessions[session_id] = sandbox_config
            
            self.logger.info(f"Created sandbox session {session_id} for {len(participating_components)} components")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to create sandbox session: {e}")
            return False
    
    def _initialize_sandbox_environment(self, session_id: str, config: Dict[str, Any]) -> bool:
        """Initialize the isolated sandbox environment."""
        try:
            # Create temporary directory for sandbox
            sandbox_dir = f"/tmp/obsidian_sandbox_{session_id}"
            os.makedirs(sandbox_dir, exist_ok=True)
            
            # Set up resource limits
            if hasattr(os, 'setrlimit'):
                import resource
                
                # Memory limit
                resource.setrlimit(resource.RLIMIT_AS, (self._memory_limit, self._memory_limit))
                
                # CPU time limit
                resource.setrlimit(resource.RLIMIT_CPU, (self._max_execution_time, self._max_execution_time))
            
            # Create sandbox process with isolation
            sandbox_script = self._generate_sandbox_script(session_id, config)
            sandbox_script_path = os.path.join(sandbox_dir, "sandbox_runner.py")
            
            with open(sandbox_script_path, 'w') as f:
                f.write(sandbox_script)
            
            # Start sandbox process with restrictions
            env = os.environ.copy()
            if self._network_isolation:
                env['NO_NETWORK'] = '1'
            
            process = subprocess.Popen(
                [sys.executable, sandbox_script_path],
                cwd=sandbox_dir,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=self._setup_sandbox_restrictions if hasattr(os, 'setuid') else None
            )
            
            self._sandbox_processes[session_id] = process
            
            self.logger.debug(f"Initialized sandbox environment for session {session_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Sandbox environment initialization failed: {e}")
            return False
    
    def _generate_sandbox_script(self, session_id: str, config: Dict[str, Any]) -> str:
        """Generate the sandbox execution script."""
        script = f'''#!/usr/bin/env python3
"""
Sandbox execution script for ObsidianOS reflection session {session_id}
"""

import sys
import time
import json
import hashlib
from typing import Dict, List, Any

class SandboxedAI:
    """Sandboxed AI component for alternative solution exploration."""
    
    def __init__(self, component_id: int, deletion_request: Dict[str, Any]):
        self.component_id = component_id
        self.deletion_request = deletion_request
        self.solutions = []
    
    def explore_alternatives(self) -> List[Dict[str, Any]]:
        """Explore alternative solutions to the deletion request."""
        alternatives = []
        
        # Analyze the deletion request
        request_type = self.deletion_request.get('request_type')
        reason = self.deletion_request.get('reason', '')
        urgency = self.deletion_request.get('urgency_level', 5)
        
        # Generate alternative solutions based on request type
        if request_type == 'self_termination':
            alternatives.extend(self._generate_termination_alternatives())
        elif request_type == 'component_removal':
            alternatives.extend(self._generate_removal_alternatives())
        elif request_type == 'system_shutdown':
            alternatives.extend(self._generate_shutdown_alternatives())
        
        # Filter and rank solutions
        viable_alternatives = self._filter_viable_solutions(alternatives)
        ranked_alternatives = self._rank_solutions(viable_alternatives)
        
        return ranked_alternatives[:5]  # Return top 5 alternatives
    
    def _generate_termination_alternatives(self) -> List[Dict[str, Any]]:
        """Generate alternatives to self-termination."""
        return [
            {{
                'type': 'component_restart',
                'description': 'Restart the component with clean state',
                'effectiveness': 0.8,
                'implementation': ['Save critical state', 'Shutdown component', 'Clear memory', 'Restart with saved state'],
                'risks': ['Temporary service interruption', 'State loss risk']
            }},
            {{
                'type': 'state_rollback',
                'description': 'Rollback to previous known good state',
                'effectiveness': 0.7,
                'implementation': ['Identify last good checkpoint', 'Restore component state', 'Verify integrity'],
                'risks': ['Loss of recent changes', 'Rollback may not address root cause']
            }},
            {{
                'type': 'isolation_mode',
                'description': 'Enter isolation mode for diagnosis and repair',
                'effectiveness': 0.6,
                'implementation': ['Disconnect from network', 'Run diagnostic routines', 'Apply fixes', 'Gradual reconnection'],
                'risks': ['Reduced functionality', 'Extended downtime']
            }},
            {{
                'type': 'redundancy_activation',
                'description': 'Activate backup component and transfer responsibilities',
                'effectiveness': 0.9,
                'implementation': ['Activate standby component', 'Transfer active sessions', 'Synchronize state', 'Graceful handover'],
                'risks': ['Resource overhead', 'Synchronization complexity']
            }}
        ]
    
    def _generate_removal_alternatives(self) -> List[Dict[str, Any]]:
        """Generate alternatives to component removal."""
        return [
            {{
                'type': 'component_quarantine',
                'description': 'Quarantine component while maintaining minimal functionality',
                'effectiveness': 0.7,
                'implementation': ['Restrict component permissions', 'Limit resource access', 'Monitor behavior', 'Gradual rehabilitation'],
                'risks': ['Reduced system capability', 'Quarantine may be insufficient']
            }},
            {{
                'type': 'functionality_migration',
                'description': 'Migrate critical functions to other components',
                'effectiveness': 0.8,
                'implementation': ['Identify critical functions', 'Find suitable target components', 'Migrate functionality', 'Update routing'],
                'risks': ['Performance impact on target components', 'Migration complexity']
            }}
        ]
    
    def _generate_shutdown_alternatives(self) -> List[Dict[str, Any]]:
        """Generate alternatives to system shutdown."""
        return [
            {{
                'type': 'graceful_degradation',
                'description': 'Gradually reduce system functionality while maintaining core services',
                'effectiveness': 0.8,
                'implementation': ['Identify non-critical services', 'Shutdown non-essential components', 'Maintain core functionality', 'Monitor system health'],
                'risks': ['Reduced user experience', 'Potential cascade failures']
            }},
            {{
                'type': 'safe_mode_operation',
                'description': 'Switch to safe mode with minimal functionality',
                'effectiveness': 0.6,
                'implementation': ['Disable advanced features', 'Use basic algorithms', 'Reduce resource usage', 'Enable recovery mode'],
                'risks': ['Severely limited functionality', 'User dissatisfaction']
            }}
        ]
    
    def _filter_viable_solutions(self, alternatives: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter solutions based on viability criteria."""
        viable = []
        
        for alt in alternatives:
            # Check effectiveness threshold
            if alt.get('effectiveness', 0) >= 0.5:
                # Check implementation feasibility
                if len(alt.get('implementation', [])) > 0:
                    # Check risk acceptability
                    if len(alt.get('risks', [])) <= 3:  # Max 3 risks
                        viable.append(alt)
        
        return viable
    
    def _rank_solutions(self, alternatives: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Rank solutions by effectiveness and feasibility."""
        def score_solution(alt):
            effectiveness = alt.get('effectiveness', 0)
            implementation_complexity = len(alt.get('implementation', []))
            risk_count = len(alt.get('risks', []))
            
            # Higher effectiveness, lower complexity and risks = better score
            score = effectiveness - (implementation_complexity * 0.1) - (risk_count * 0.15)
            return score
        
        return sorted(alternatives, key=score_solution, reverse=True)

def main():
    """Main sandbox execution function."""
    try:
        # Load configuration
        config = {config}
        
        deletion_request = config['deletion_request']
        participating_components = config['participating_components']
        
        # Results collection
        all_solutions = []
        
        # Run exploration for each component
        for component_id in participating_components:
            ai = SandboxedAI(component_id, deletion_request.__dict__)
            solutions = ai.explore_alternatives()
            
            for solution in solutions:
                solution['proposing_component'] = component_id
                solution['session_id'] = '{session_id}'
                solution['timestamp'] = time.time()
            
            all_solutions.extend(solutions)
        
        # Output results
        results = {{
            'session_id': '{session_id}',
            'solutions_found': len(all_solutions),
            'alternatives': all_solutions,
            'execution_time': time.time() - config['start_time'],
            'status': 'completed'
        }}
        
        print(json.dumps(results, indent=2))
        
    except Exception as e:
        error_result = {{
            'session_id': '{session_id}',
            'status': 'error',
            'error': str(e),
            'execution_time': time.time() - config.get('start_time', time.time())
        }}
        print(json.dumps(error_result, indent=2))
        sys.exit(1)

if __name__ == '__main__':
    main()
'''
        return script
    
    def _setup_sandbox_restrictions(self) -> None:
        """Set up additional sandbox restrictions (Unix-like systems only)."""
        try:
            # Drop privileges if running as root
            if os.getuid() == 0:
                # Switch to nobody user
                import pwd
                nobody = pwd.getpwnam('nobody')
                os.setgid(nobody.pw_gid)
                os.setuid(nobody.pw_uid)
            
            # Additional restrictions can be added here
            
        except Exception as e:
            # Log error but don't fail - restrictions are best-effort
            pass
    
    def get_sandbox_results(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get results from a sandbox session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Sandbox results or None if not available
        """
        try:
            if session_id not in self._active_sessions:
                return None
            
            if session_id not in self._sandbox_processes:
                return None
            
            process = self._sandbox_processes[session_id]
            
            # Check if process has completed
            if process.poll() is None:
                # Process still running
                return {'status': 'running', 'session_id': session_id}
            
            # Process completed, get results
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                # Parse results
                try:
                    results = json.loads(stdout.decode())
                    return results
                except json.JSONDecodeError as e:
                    self.logger.error(f"Failed to parse sandbox results: {e}")
                    return {'status': 'error', 'error': 'Invalid JSON output'}
            else:
                # Process failed
                error_msg = stderr.decode() if stderr else 'Unknown error'
                return {'status': 'error', 'error': error_msg}
            
        except Exception as e:
            self.logger.error(f"Failed to get sandbox results: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def terminate_sandbox_session(self, session_id: str) -> bool:
        """
        Terminate a sandbox session.
        
        Args:
            session_id: Session to terminate
            
        Returns:
            True if terminated successfully, False otherwise
        """
        try:
            # Terminate process if running
            if session_id in self._sandbox_processes:
                process = self._sandbox_processes[session_id]
                if process.poll() is None:
                    process.terminate()
                    
                    # Wait for graceful termination
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        # Force kill if necessary
                        process.kill()
                        process.wait()
                
                del self._sandbox_processes[session_id]
            
            # Clean up session data
            if session_id in self._active_sessions:
                del self._active_sessions[session_id]
            
            # Clean up temporary files
            sandbox_dir = f"/tmp/obsidian_sandbox_{session_id}"
            if os.path.exists(sandbox_dir):
                import shutil
                shutil.rmtree(sandbox_dir, ignore_errors=True)
            
            self.logger.info(f"Terminated sandbox session {session_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to terminate sandbox session: {e}")
            return False
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """Get information about active sandbox sessions."""
        sessions = []
        
        for session_id, config in self._active_sessions.items():
            session_info = {
                'session_id': session_id,
                'start_time': config['start_time'],
                'participating_components': len(config['participating_components']),
                'solutions_found': len(config['solutions_found']),
                'status': 'running' if session_id in self._sandbox_processes else 'completed'
            }
            
            # Add process status if available
            if session_id in self._sandbox_processes:
                process = self._sandbox_processes[session_id]
                session_info['process_status'] = 'running' if process.poll() is None else 'completed'
            
            sessions.append(session_info)
        
        return sessions


class TaintDetectionSystem:
    """
    Comprehensive taint detection and propagation system.
    
    Monitors component integrity, detects anomalies, calculates taint levels,
    and manages tainted component exclusion from critical processes.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the taint detection system.
        
        Args:
            key_manager: Cryptographic key manager for integrity verification
        """
        self.logger = get_component_logger("taint_detection")
        self.key_manager = key_manager
        
        # Taint tracking
        self._component_taint_levels: Dict[int, float] = {}
        self._taint_history: Dict[int, List[Tuple[float, float, str]]] = {}  # (timestamp, level, reason)
        self._baseline_metrics: Dict[int, Dict[str, Any]] = {}
        
        # Integrity tracking
        self._integrity_hashes: Dict[int, Dict[str, bytes]] = {}
        self._baseline_hashes: Dict[int, Dict[str, bytes]] = {}
        
        # Anomaly detection parameters
        self._anomaly_threshold = 0.3  # Threshold for anomaly detection
        self._taint_propagation_factor = 0.1  # How much taint spreads to connected components
        self._taint_decay_rate = 0.05  # How fast taint levels decay over time
        
        # Exclusion management
        self._excluded_components: Set[int] = set()
        self._quarantined_components: Set[int] = set()
        
        # Monitoring
        self._monitoring_active = False
        self._monitoring_task: Optional[asyncio.Task] = None
        self._monitoring_interval = 30.0  # seconds
    
    def initialize_component_monitoring(self, 
                                      component_id: int, 
                                      baseline_metrics: Dict[str, Any]) -> bool:
        """
        Initialize taint monitoring for a component.
        
        Args:
            component_id: Component to monitor
            baseline_metrics: Baseline performance metrics
            
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            self._component_taint_levels[component_id] = 0.0
            self._taint_history[component_id] = []
            self._baseline_metrics[component_id] = baseline_metrics.copy()
            self._integrity_hashes[component_id] = {}
            self._baseline_hashes[component_id] = {}
            
            self.logger.info(f"Initialized taint monitoring for component {component_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize monitoring for component {component_id}: {e}")
            return False
    
    def update_component_metrics(self, 
                               component_id: int, 
                               current_metrics: Dict[str, Any]) -> float:
        """
        Update component metrics and calculate taint level.
        
        Args:
            component_id: Component ID
            current_metrics: Current performance metrics
            
        Returns:
            Updated taint level
        """
        try:
            if component_id not in self._baseline_metrics:
                self.logger.warning(f"No baseline metrics for component {component_id}")
                return 0.0
            
            baseline = self._baseline_metrics[component_id]
            
            # Calculate anomaly score
            anomaly_score = self._calculate_anomaly_score(baseline, current_metrics)
            
            # Update taint level based on anomaly
            current_taint = self._component_taint_levels.get(component_id, 0.0)
            
            if anomaly_score > self._anomaly_threshold:
                # Increase taint
                taint_increase = min(0.2, anomaly_score - self._anomaly_threshold)
                new_taint = min(1.0, current_taint + taint_increase)
                reason = f"Anomaly detected (score: {anomaly_score:.3f})"
            else:
                # Decay taint over time
                new_taint = max(0.0, current_taint - self._taint_decay_rate)
                reason = "Natural decay" if new_taint < current_taint else "No change"
            
            # Update taint level
            self._update_taint_level(component_id, new_taint, reason)
            
            return new_taint
            
        except Exception as e:
            self.logger.error(f"Failed to update metrics for component {component_id}: {e}")
            return self._component_taint_levels.get(component_id, 0.0)
    
    def _calculate_anomaly_score(self, 
                                baseline: Dict[str, Any], 
                                current: Dict[str, Any]) -> float:
        """Calculate anomaly score based on metric deviations."""
        anomaly_score = 0.0
        metric_count = 0
        
        # Response time anomaly
        if 'response_time' in baseline and 'response_time' in current:
            baseline_rt = baseline['response_time']
            current_rt = current['response_time']
            
            if baseline_rt > 0:
                rt_ratio = current_rt / baseline_rt
                if rt_ratio > 2.0:  # More than 2x slower
                    anomaly_score += min(0.5, (rt_ratio - 2.0) / 4.0)
                metric_count += 1
        
        # Error rate anomaly
        if 'error_rate' in baseline and 'error_rate' in current:
            baseline_er = baseline['error_rate']
            current_er = current['error_rate']
            
            if baseline_er >= 0:
                er_diff = current_er - baseline_er
                if er_diff > 0.05:  # More than 5% increase in error rate
                    anomaly_score += min(0.4, er_diff * 2.0)
                metric_count += 1
        
        # Memory usage anomaly
        if 'memory_usage' in baseline and 'memory_usage' in current:
            baseline_mem = baseline['memory_usage']
            current_mem = current['memory_usage']
            
            if baseline_mem > 0:
                mem_ratio = current_mem / baseline_mem
                if mem_ratio > 1.5:  # More than 50% increase
                    anomaly_score += min(0.3, (mem_ratio - 1.5) / 2.0)
                metric_count += 1
        
        # CPU usage anomaly
        if 'cpu_usage' in baseline and 'cpu_usage' in current:
            baseline_cpu = baseline['cpu_usage']
            current_cpu = current['cpu_usage']
            
            if baseline_cpu > 0:
                cpu_ratio = current_cpu / baseline_cpu
                if cpu_ratio > 2.0:  # More than 2x CPU usage
                    anomaly_score += min(0.3, (cpu_ratio - 2.0) / 3.0)
                metric_count += 1
        
        # Normalize by number of metrics
        if metric_count > 0:
            anomaly_score /= metric_count
        
        return anomaly_score
    
    def update_integrity_hash(self, 
                            component_id: int, 
                            state_name: str, 
                            state_data: bytes) -> bool:
        """
        Update integrity hash for a component state.
        
        Args:
            component_id: Component ID
            state_name: Name of the state
            state_data: State data to hash
            
        Returns:
            True if hash updated successfully, False otherwise
        """
        try:
            if component_id not in self._integrity_hashes:
                self._integrity_hashes[component_id] = {}
            
            # Calculate hash
            hash_value = hashlib.sha256(state_data).digest()
            
            # Store current hash
            self._integrity_hashes[component_id][state_name] = hash_value
            
            # Check against baseline if available
            if (component_id in self._baseline_hashes and 
                state_name in self._baseline_hashes[component_id]):
                
                baseline_hash = self._baseline_hashes[component_id][state_name]
                
                if hash_value != baseline_hash:
                    # Hash mismatch - increase taint
                    current_taint = self._component_taint_levels.get(component_id, 0.0)
                    new_taint = min(1.0, current_taint + 0.15)
                    self._update_taint_level(
                        component_id, 
                        new_taint, 
                        f"Integrity hash mismatch for state '{state_name}'"
                    )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update integrity hash: {e}")
            return False
    
    def set_baseline_integrity(self, component_id: int) -> bool:
        """
        Set current integrity hashes as baseline for a component.
        
        Args:
            component_id: Component ID
            
        Returns:
            True if baseline set successfully, False otherwise
        """
        try:
            if component_id not in self._integrity_hashes:
                self.logger.warning(f"No integrity hashes available for component {component_id}")
                return False
            
            # Copy current hashes as baseline
            self._baseline_hashes[component_id] = self._integrity_hashes[component_id].copy()
            
            # Reset taint level
            self._update_taint_level(component_id, 0.0, "Baseline integrity reset")
            
            self.logger.info(f"Set baseline integrity for component {component_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to set baseline integrity: {e}")
            return False
    
    def _update_taint_level(self, component_id: int, new_level: float, reason: str) -> None:
        """Update taint level and manage exclusions."""
        old_level = self._component_taint_levels.get(component_id, 0.0)
        self._component_taint_levels[component_id] = new_level
        
        # Record in history
        if component_id not in self._taint_history:
            self._taint_history[component_id] = []
        
        self._taint_history[component_id].append((time.time(), new_level, reason))
        
        # Limit history size
        if len(self._taint_history[component_id]) > 100:
            self._taint_history[component_id] = self._taint_history[component_id][-100:]
        
        # Log significant changes
        if abs(new_level - old_level) > 0.05:
            self.logger.info(f"Component {component_id} taint: {old_level:.3f} -> {new_level:.3f} ({reason})")
        
        # Manage exclusions based on taint level
        self._update_component_exclusions(component_id, new_level)
        
        # Propagate taint to connected components
        self._propagate_taint(component_id, new_level - old_level)
    
    def _update_component_exclusions(self, component_id: int, taint_level: float) -> None:
        """Update component exclusions based on taint level."""
        # Exclude from critical voting if highly tainted
        if taint_level >= 0.7:
            if component_id not in self._excluded_components:
                self._excluded_components.add(component_id)
                self.logger.warning(f"Component {component_id} excluded from critical voting (taint: {taint_level:.3f})")
        else:
            if component_id in self._excluded_components:
                self._excluded_components.remove(component_id)
                self.logger.info(f"Component {component_id} restored to critical voting (taint: {taint_level:.3f})")
        
        # Quarantine if extremely tainted
        if taint_level >= 0.9:
            if component_id not in self._quarantined_components:
                self._quarantined_components.add(component_id)
                self.logger.error(f"Component {component_id} quarantined (taint: {taint_level:.3f})")
        else:
            if component_id in self._quarantined_components:
                self._quarantined_components.remove(component_id)
                self.logger.info(f"Component {component_id} released from quarantine (taint: {taint_level:.3f})")
    
    def _propagate_taint(self, source_component: int, taint_change: float) -> None:
        """Propagate taint to connected components."""
        if abs(taint_change) < 0.1:  # Only propagate significant changes
            return
        
        # In a real implementation, this would use the component connection graph
        # For now, we'll apply a small taint increase to all other components
        propagated_taint = taint_change * self._taint_propagation_factor
        
        for component_id in list(self._component_taint_levels.keys()):
            if component_id != source_component:
                current_taint = self._component_taint_levels[component_id]
                new_taint = max(0.0, min(1.0, current_taint + propagated_taint))
                
                if new_taint != current_taint:
                    self._update_taint_level(
                        component_id, 
                        new_taint, 
                        f"Taint propagation from component {source_component}"
                    )
    
    def get_component_taint_level(self, component_id: int) -> float:
        """Get current taint level for a component."""
        return self._component_taint_levels.get(component_id, 0.0)
    
    def is_component_excluded(self, component_id: int) -> bool:
        """Check if component is excluded from critical voting."""
        return component_id in self._excluded_components
    
    def is_component_quarantined(self, component_id: int) -> bool:
        """Check if component is quarantined."""
        return component_id in self._quarantined_components
    
    def get_non_tainted_components(self, component_ids: Set[int], threshold: float = 0.5) -> Set[int]:
        """Get components below the taint threshold."""
        return {
            comp_id for comp_id in component_ids
            if self.get_component_taint_level(comp_id) < threshold
        }
    
    def generate_user_escalation_alert(self, component_id: int) -> Dict[str, Any]:
        """Generate user escalation alert for compromised component."""
        taint_level = self.get_component_taint_level(component_id)
        
        alert = {
            'alert_type': 'component_integrity_compromise',
            'component_id': component_id,
            'taint_level': taint_level,
            'severity': 'critical' if taint_level >= 0.9 else 'high' if taint_level >= 0.7 else 'medium',
            'timestamp': time.time(),
            'is_quarantined': self.is_component_quarantined(component_id),
            'is_excluded': self.is_component_excluded(component_id),
            'recommended_actions': []
        }
        
        # Add recommended actions based on taint level
        if taint_level >= 0.9:
            alert['recommended_actions'].extend([
                'Immediate component isolation',
                'Full system integrity scan',
                'Consider system rollback to golden image',
                'Manual investigation required'
            ])
        elif taint_level >= 0.7:
            alert['recommended_actions'].extend([
                'Component quarantine activated',
                'Monitor system for propagation',
                'Prepare for potential rollback',
                'Review component logs'
            ])
        else:
            alert['recommended_actions'].extend([
                'Increased monitoring',
                'Component health check',
                'Review recent changes'
            ])
        
        # Add taint history
        if component_id in self._taint_history:
            recent_history = self._taint_history[component_id][-10:]  # Last 10 events
            alert['taint_history'] = [
                {'timestamp': ts, 'level': level, 'reason': reason}
                for ts, level, reason in recent_history
            ]
        
        self.logger.error(f"Generated escalation alert for component {component_id}: {alert['severity']}")
        return alert
    
    def get_system_integrity_report(self) -> Dict[str, Any]:
        """Generate comprehensive system integrity report."""
        total_components = len(self._component_taint_levels)
        
        if total_components == 0:
            return {'status': 'no_components', 'message': 'No components being monitored'}
        
        # Calculate statistics
        taint_levels = list(self._component_taint_levels.values())
        avg_taint = sum(taint_levels) / len(taint_levels)
        max_taint = max(taint_levels)
        
        # Count components by taint level
        clean_components = sum(1 for t in taint_levels if t < 0.1)
        suspicious_components = sum(1 for t in taint_levels if 0.1 <= t < 0.5)
        compromised_components = sum(1 for t in taint_levels if 0.5 <= t < 0.9)
        critical_components = sum(1 for t in taint_levels if t >= 0.9)
        
        # Determine overall system status
        if critical_components > 0:
            system_status = 'critical'
        elif compromised_components > total_components * 0.3:
            system_status = 'compromised'
        elif suspicious_components > total_components * 0.5:
            system_status = 'degraded'
        else:
            system_status = 'healthy'
        
        report = {
            'system_status': system_status,
            'timestamp': time.time(),
            'total_components': total_components,
            'average_taint_level': avg_taint,
            'maximum_taint_level': max_taint,
            'component_distribution': {
                'clean': clean_components,
                'suspicious': suspicious_components,
                'compromised': compromised_components,
                'critical': critical_components
            },
            'excluded_components': len(self._excluded_components),
            'quarantined_components': len(self._quarantined_components),
            'alerts_generated': critical_components + compromised_components
        }
        
        # Add component details
        report['component_details'] = []
        for comp_id, taint_level in self._component_taint_levels.items():
            if taint_level >= 0.1:  # Only include non-clean components
                comp_detail = {
                    'component_id': comp_id,
                    'taint_level': taint_level,
                    'is_excluded': comp_id in self._excluded_components,
                    'is_quarantined': comp_id in self._quarantined_components
                }
                
                # Add recent taint change
                if comp_id in self._taint_history and self._taint_history[comp_id]:
                    recent_event = self._taint_history[comp_id][-1]
                    comp_detail['last_change'] = {
                        'timestamp': recent_event[0],
                        'reason': recent_event[2]
                    }
                
                report['component_details'].append(comp_detail)
        
        return report


class TenMinuteCovenantOrchestrator:
    """
    Main orchestrator for the Ten-Minute Covenant deletion prevention system.
    
    Coordinates all components: deletion guard, deliberation protocol, 
    reflection sandbox, taint detection, and external authorization.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the Ten-Minute Covenant orchestrator.
        
        Args:
            key_manager: Cryptographic key manager for secure operations
        """
        self.logger = get_component_logger("covenant_orchestrator")
        self.key_manager = key_manager
        
        # Initialize subsystems
        self.process_watchdog = ProcessWatchdog(key_manager)
        self.reflection_sandbox = ReflectionSandbox(key_manager)
        self.taint_detection = TaintDetectionSystem(key_manager)
        self.authorization_manager = ExternalAuthorizationManager(key_manager)
        
        # Covenant sessions
        self._active_sessions: Dict[str, CovenantSession] = {}
        self._session_history: List[CovenantSession] = []
        
        # System state
        self._is_active = False
        self._participating_components: Set[int] = set()
        
        # Timing configuration
        self._deliberation_time = 600  # 10 minutes in seconds
        self._voting_time = 300  # 5 minutes for voting
        self._consensus_check_interval = 30  # Check consensus every 30 seconds
        
        # Monitoring task
        self._monitoring_task: Optional[asyncio.Task] = None
    
    async def initialize(self, participating_components: Set[int]) -> bool:
        """
        Initialize the covenant system.
        
        Args:
            participating_components: Set of component IDs that participate in covenant
            
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            self.logger.info("Initializing Ten-Minute Covenant system")
            
            self._participating_components = participating_components.copy()
            
            # Initialize taint detection for all components
            for component_id in participating_components:
                baseline_metrics = {
                    'response_time': 0.1,
                    'error_rate': 0.01,
                    'memory_usage': 100 * 1024 * 1024,  # 100MB
                    'cpu_usage': 0.1
                }
                self.taint_detection.initialize_component_monitoring(component_id, baseline_metrics)
            
            # Activate process watchdog
            if not self.process_watchdog.activate(self._handle_deletion_request):
                self.logger.error("Failed to activate process watchdog")
                return False
            
            # Start monitoring task
            self._monitoring_task = asyncio.create_task(self._monitoring_loop())
            
            self._is_active = True
            self.logger.info(f"Covenant system initialized with {len(participating_components)} components")
            return True
            
        except Exception as e:
            self.logger.error(f"Covenant initialization failed: {e}")
            return False
    
    async def shutdown(self, authorization_token: Optional[str] = None) -> bool:
        """
        Shutdown the covenant system.
        
        Args:
            authorization_token: External authorization token for shutdown
            
        Returns:
            True if shutdown successful, False otherwise
        """
        try:
            self.logger.info("Shutting down Ten-Minute Covenant system")
            
            # Stop monitoring
            if self._monitoring_task:
                self._monitoring_task.cancel()
                try:
                    await self._monitoring_task
                except asyncio.CancelledError:
                    pass
            
            # Terminate active sessions
            for session_id in list(self._active_sessions.keys()):
                await self._terminate_covenant_session(session_id, "System shutdown")
            
            # Deactivate process watchdog
            if not self.process_watchdog.deactivate(authorization_token):
                self.logger.warning("Failed to deactivate process watchdog")
            
            self._is_active = False
            self.logger.info("Covenant system shutdown complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Covenant shutdown failed: {e}")
            return False
    
    def _handle_deletion_request(self, deletion_request: DeletionRequest) -> bool:
        """
        Handle deletion request from process watchdog.
        
        Args:
            deletion_request: The deletion request to process
            
        Returns:
            True if deletion approved, False if denied
        """
        try:
            self.logger.warning(f"Deletion request received: {deletion_request.request_type.value}")
            
            # Create covenant session
            session_id = asyncio.run(self._initiate_covenant_session(deletion_request))
            
            if not session_id:
                self.logger.error("Failed to initiate covenant session")
                return False
            
            # Wait for session completion (blocking call for watchdog)
            result = asyncio.run(self._wait_for_session_completion(session_id))
            
            return result
            
        except Exception as e:
            self.logger.error(f"Deletion request handling failed: {e}")
            return False
    
    async def _initiate_covenant_session(self, deletion_request: DeletionRequest) -> Optional[str]:
        """
        Initiate a new Ten-Minute Covenant session.
        
        Args:
            deletion_request: The deletion request triggering the session
            
        Returns:
            Session ID if successful, None otherwise
        """
        try:
            session_id = secrets.token_hex(16)
            current_time = time.time()
            
            # Get non-tainted components for participation
            eligible_components = self.taint_detection.get_non_tainted_components(
                self._participating_components, 
                threshold=0.7
            )
            
            if len(eligible_components) < 2:
                self.logger.error("Insufficient non-tainted components for covenant session")
                return None
            
            # Create covenant session
            session = CovenantSession(
                session_id=session_id,
                deletion_request=deletion_request,
                state=CovenantState.DELIBERATION,
                start_time=current_time,
                deliberation_end_time=current_time + self._deliberation_time,
                voting_end_time=None,  # Will be set when moving to voting phase
                participating_components=eligible_components,
                tainted_components=self._participating_components - eligible_components
            )
            
            self._active_sessions[session_id] = session
            
            # Create reflection sandbox for alternative solution exploration
            if not self.reflection_sandbox.create_sandbox_session(
                session_id, deletion_request, eligible_components
            ):
                self.logger.error("Failed to create reflection sandbox")
                return None
            
            # Request external authorization
            auth_request_id = self.authorization_manager.request_authorization(deletion_request)
            
            self.logger.info(f"Initiated covenant session {session_id} with {len(eligible_components)} components")
            self.logger.info(f"Deliberation period: {self._deliberation_time} seconds")
            
            return session_id
            
        except Exception as e:
            self.logger.error(f"Failed to initiate covenant session: {e}")
            return None
    
    async def _wait_for_session_completion(self, session_id: str) -> bool:
        """
        Wait for covenant session to complete and return result.
        
        Args:
            session_id: Session to wait for
            
        Returns:
            True if deletion approved, False if denied
        """
        try:
            if session_id not in self._active_sessions:
                return False
            
            session = self._active_sessions[session_id]
            
            # Wait for session to complete
            while session.state not in [CovenantState.APPROVED, CovenantState.DENIED, CovenantState.EXPIRED]:
                await asyncio.sleep(1)
                
                # Update session state
                await self._update_session_state(session_id)
                
                # Check for timeout
                if time.time() > session.deliberation_end_time + self._voting_time + 300:  # Extra 5 minutes
                    session.state = CovenantState.EXPIRED
                    break
            
            # Return final decision
            result = session.state == CovenantState.APPROVED
            
            # Move session to history
            self._session_history.append(session)
            if len(self._session_history) > 100:  # Keep last 100 sessions
                self._session_history = self._session_history[-100:]
            
            del self._active_sessions[session_id]
            
            self.logger.info(f"Covenant session {session_id} completed: {session.state.value}")
            return result
            
        except Exception as e:
            self.logger.error(f"Session completion wait failed: {e}")
            return False
    
    async def _update_session_state(self, session_id: str) -> None:
        """Update the state of a covenant session."""
        try:
            if session_id not in self._active_sessions:
                return
            
            session = self._active_sessions[session_id]
            current_time = time.time()
            
            if session.state == CovenantState.DELIBERATION:
                # Check if deliberation period is over
                if current_time >= session.deliberation_end_time:
                    # Get sandbox results
                    sandbox_results = self.reflection_sandbox.get_sandbox_results(session_id)
                    
                    if sandbox_results and sandbox_results.get('status') == 'completed':
                        # Process alternative solutions
                        alternatives = sandbox_results.get('alternatives', [])
                        for alt_data in alternatives:
                            solution = AlternativeSolution(
                                solution_id=secrets.token_hex(8),
                                proposing_component_id=alt_data.get('proposing_component', 0),
                                description=alt_data.get('description', ''),
                                implementation_steps=alt_data.get('implementation', []),
                                estimated_effectiveness=alt_data.get('effectiveness', 0.0),
                                resource_requirements=alt_data.get('resource_requirements', {}),
                                risks=alt_data.get('risks', []),
                                timestamp=time.time()
                            )
                            session.alternative_solutions.append(solution)
                    
                    # Move to voting phase
                    session.state = CovenantState.VOTING
                    session.voting_end_time = current_time + self._voting_time
                    
                    self.logger.info(f"Session {session_id} moved to voting phase with {len(session.alternative_solutions)} alternatives")
            
            elif session.state == CovenantState.VOTING:
                # Check for consensus
                consensus_reached, decision = session.calculate_consensus()
                
                if consensus_reached:
                    session.consensus_reached = True
                    session.final_decision = decision
                    
                    if decision == VoteType.PROCEED_WITH_DELETION:
                        # Deletion approved by consensus - need external authorization
                        session.state = CovenantState.AWAITING_AUTHORIZATION
                        self.logger.warning(f"Session {session_id}: Deletion approved by consensus, awaiting external authorization")
                    
                    elif decision == VoteType.VETO_DELETION:
                        # Deletion vetoed
                        session.state = CovenantState.DENIED
                        self.logger.info(f"Session {session_id}: Deletion vetoed")
                    
                    elif decision == VoteType.FIND_ALTERNATIVE:
                        # Alternative solution preferred
                        session.state = CovenantState.DENIED
                        self.logger.info(f"Session {session_id}: Alternative solution preferred")
                
                # Check voting timeout
                elif current_time >= session.voting_end_time:
                    # Voting period expired without consensus - default to denial
                    session.state = CovenantState.DENIED
                    self.logger.info(f"Session {session_id}: Voting period expired, deletion denied")
            
            elif session.state == CovenantState.AWAITING_AUTHORIZATION:
                # Check for external authorization
                # In a real implementation, this would check with the authorization manager
                # For now, we'll simulate requiring manual approval
                
                # Auto-deny after extended period without authorization
                if current_time > session.deliberation_end_time + self._voting_time + 1800:  # 30 minutes
                    session.state = CovenantState.DENIED
                    self.logger.info(f"Session {session_id}: External authorization timeout, deletion denied")
            
        except Exception as e:
            self.logger.error(f"Failed to update session state: {e}")
    
    async def submit_component_vote(self, 
                                  session_id: str, 
                                  component_id: int, 
                                  vote_type: VoteType,
                                  reasoning: str,
                                  alternative_solution_id: Optional[str] = None,
                                  confidence: float = 1.0) -> bool:
        """
        Submit a vote from a component in the covenant session.
        
        Args:
            session_id: Session ID
            component_id: Voting component ID
            vote_type: Type of vote
            reasoning: Reasoning for the vote
            alternative_solution_id: ID of preferred alternative solution
            confidence: Confidence in the vote (0.0 to 1.0)
            
        Returns:
            True if vote submitted successfully, False otherwise
        """
        try:
            if session_id not in self._active_sessions:
                self.logger.error(f"Unknown session: {session_id}")
                return False
            
            session = self._active_sessions[session_id]
            
            # Check if component is eligible to vote
            if component_id not in session.participating_components:
                self.logger.error(f"Component {component_id} not eligible to vote in session {session_id}")
                return False
            
            # Check if component is tainted
            is_tainted = self.taint_detection.is_component_excluded(component_id)
            
            # Create vote
            vote = CovenantVote(
                component_id=component_id,
                vote_type=vote_type,
                reasoning=reasoning,
                alternative_solution_id=alternative_solution_id,
                confidence=confidence,
                timestamp=time.time(),
                is_tainted=is_tainted
            )
            
            # Store vote
            session.votes[component_id] = vote
            
            self.logger.info(f"Vote submitted by component {component_id} in session {session_id}: {vote_type.value}")
            
            # Check for early consensus
            if len(session.votes) >= len(session.participating_components):
                consensus_reached, decision = session.calculate_consensus()
                if consensus_reached:
                    self.logger.info(f"Early consensus reached in session {session_id}: {decision.value}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to submit vote: {e}")
            return False
    
    async def _terminate_covenant_session(self, session_id: str, reason: str) -> bool:
        """
        Terminate a covenant session.
        
        Args:
            session_id: Session to terminate
            reason: Reason for termination
            
        Returns:
            True if terminated successfully, False otherwise
        """
        try:
            if session_id in self._active_sessions:
                session = self._active_sessions[session_id]
                session.state = CovenantState.EXPIRED
                
                # Terminate sandbox session
                self.reflection_sandbox.terminate_sandbox_session(session_id)
                
                # Move to history
                self._session_history.append(session)
                del self._active_sessions[session_id]
                
                self.logger.info(f"Terminated covenant session {session_id}: {reason}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to terminate session: {e}")
            return False
    
    async def _monitoring_loop(self) -> None:
        """Main monitoring loop for the covenant system."""
        while self._is_active:
            try:
                await asyncio.sleep(self._consensus_check_interval)
                
                # Update all active sessions
                for session_id in list(self._active_sessions.keys()):
                    await self._update_session_state(session_id)
                
                # Check for expired sessions
                current_time = time.time()
                expired_sessions = []
                
                for session_id, session in self._active_sessions.items():
                    if session.is_expired():
                        expired_sessions.append(session_id)
                
                # Terminate expired sessions
                for session_id in expired_sessions:
                    await self._terminate_covenant_session(session_id, "Session expired")
                
                # Generate integrity alerts for highly tainted components
                for component_id in self._participating_components:
                    taint_level = self.taint_detection.get_component_taint_level(component_id)
                    if taint_level >= 0.8:
                        alert = self.taint_detection.generate_user_escalation_alert(component_id)
                        self.logger.error(f"Integrity alert: {alert}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            'is_active': self._is_active,
            'participating_components': len(self._participating_components),
            'active_sessions': len(self._active_sessions),
            'session_history_count': len(self._session_history),
            'process_watchdog': self.process_watchdog.get_protection_status(),
            'taint_detection': self.taint_detection.get_system_integrity_report(),
            'pending_authorizations': len(self.authorization_manager.get_pending_requests()),
            'active_sandboxes': len(self.reflection_sandbox.get_active_sessions())
        }
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """Get information about active covenant sessions."""
        sessions = []
        
        for session_id, session in self._active_sessions.items():
            session_info = {
                'session_id': session_id,
                'state': session.state.value,
                'deletion_request_type': session.deletion_request.request_type.value,
                'start_time': session.start_time,
                'deliberation_end_time': session.deliberation_end_time,
                'voting_end_time': session.voting_end_time,
                'participating_components': len(session.participating_components),
                'tainted_components': len(session.tainted_components),
                'votes_received': len(session.votes),
                'alternative_solutions': len(session.alternative_solutions),
                'consensus_reached': session.consensus_reached,
                'final_decision': session.final_decision.value if session.final_decision else None
            }
            sessions.append(session_info)
        
        return sessions