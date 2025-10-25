"""
Consciousness-Inspired Architectures for ObsidianOS

This module implements consciousness-inspired computational architectures including:
- Global Workspace Theory (GWT) for unified consciousness
- Integrated Information Theory (IIT) measures for consciousness quantification
- Attention Schema Theory (AST) for self-awareness mechanisms
- Higher-order thought processes for metacognitive capabilities

Requirements: 4.1, 4.2, 4.4
"""

import asyncio
import numpy as np
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import logging
from abc import ABC, abstractmethod
import math
from collections import defaultdict, deque
import time

from obsidian_os.utils.logging import get_component_logger
from obsidian_os.security.binary_frame import BinaryFrame


class ConsciousnessLevel(Enum):
    """Levels of consciousness based on IIT measures"""
    UNCONSCIOUS = 0
    MINIMAL = 1
    BASIC = 2
    REFLECTIVE = 3
    METACOGNITIVE = 4


@dataclass
class AttentionState:
    """Represents the current attention state of the system"""
    focus_target: str
    attention_strength: float  # 0.0 to 1.0
    duration: float
    competing_targets: List[Tuple[str, float]]
    meta_attention: float  # attention to attention itself


@dataclass
class GlobalWorkspaceContent:
    """Content in the global workspace"""
    content_id: str
    data: Any
    source_component: str
    activation_level: float
    timestamp: float
    consciousness_level: ConsciousnessLevel
    attention_weight: float = 0.0


@dataclass
class MetacognitiveState:
    """State of metacognitive processes"""
    self_model_accuracy: float
    confidence_in_knowledge: float
    learning_rate_estimate: float
    cognitive_load: float
    strategy_effectiveness: Dict[str, float] = field(default_factory=dict)


class GlobalWorkspaceTheory:
    """
    Implementation of Global Workspace Theory for unified consciousness.
    
    The global workspace acts as a central hub where information from different
    components becomes globally available and can influence system-wide behavior.
    """
    
    def __init__(self, max_workspace_size: int = 10, decay_rate: float = 0.1):
        self.logger = get_component_logger("GlobalWorkspace")
        self.max_workspace_size = max_workspace_size
        self.decay_rate = decay_rate
        
        # Global workspace contents
        self.workspace: List[GlobalWorkspaceContent] = []
        self.component_subscriptions: Dict[str, Set[str]] = defaultdict(set)
        self.activation_history: deque = deque(maxlen=1000)
        
        # Competition and coalition mechanisms
        self.coalitions: Dict[str, List[str]] = {}
        self.competition_threshold = 0.7
        
    async def broadcast_to_workspace(self, content: GlobalWorkspaceContent) -> bool:
        """Broadcast content to the global workspace"""
        try:
            # Check if content meets consciousness threshold
            if content.activation_level < 0.3:
                return False
                
            # Add to workspace with competition resolution
            await self._resolve_competition(content)
            
            # Notify subscribed components
            await self._notify_subscribers(content)
            
            self.activation_history.append({
                'timestamp': time.time(),
                'content_id': content.content_id,
                'activation': content.activation_level
            })
            
            self.logger.info(f"Broadcasted content {content.content_id} to global workspace")
            return True
            
        except Exception as e:
            self.logger.error(f"Error broadcasting to workspace: {e}")
            return False
    
    async def _resolve_competition(self, new_content: GlobalWorkspaceContent):
        """Resolve competition for workspace access"""
        # Remove expired content
        current_time = time.time()
        self.workspace = [
            content for content in self.workspace
            if current_time - content.timestamp < 30.0  # 30 second expiry
        ]
        
        # Apply decay to existing content
        for content in self.workspace:
            age = current_time - content.timestamp
            content.activation_level *= math.exp(-self.decay_rate * age)
        
        # Add new content
        self.workspace.append(new_content)
        
        # Sort by activation level and keep top N
        self.workspace.sort(key=lambda x: x.activation_level, reverse=True)
        if len(self.workspace) > self.max_workspace_size:
            self.workspace = self.workspace[:self.max_workspace_size]
    
    async def _notify_subscribers(self, content: GlobalWorkspaceContent):
        """Notify components subscribed to this type of content"""
        content_type = content.source_component
        if content_type in self.component_subscriptions:
            for subscriber in self.component_subscriptions[content_type]:
                # In a real implementation, this would send notifications
                self.logger.debug(f"Notifying {subscriber} of content {content.content_id}")
    
    def subscribe_component(self, component_id: str, content_types: List[str]):
        """Subscribe a component to specific content types"""
        for content_type in content_types:
            self.component_subscriptions[content_type].add(component_id)
    
    def get_current_workspace_state(self) -> List[GlobalWorkspaceContent]:
        """Get current contents of the global workspace"""
        return self.workspace.copy()


class IntegratedInformationTheory:
    """
    Implementation of Integrated Information Theory (IIT) measures for
    consciousness quantification.
    
    Computes Phi (Φ) values to measure integrated information and
    consciousness levels in the system.
    """
    
    def __init__(self):
        self.logger = get_component_logger("IIT")
        self.component_connections: Dict[str, Set[str]] = defaultdict(set)
        self.information_flows: Dict[Tuple[str, str], float] = {}
        
    def add_component_connection(self, source: str, target: str, strength: float):
        """Add a connection between components with given strength"""
        self.component_connections[source].add(target)
        self.information_flows[(source, target)] = strength
    
    def compute_phi(self, component_set: Set[str]) -> float:
        """
        Compute the integrated information (Phi) for a set of components.
        
        This is a simplified implementation of IIT's Phi calculation.
        """
        if len(component_set) < 2:
            return 0.0
        
        try:
            # Calculate information integration
            total_connections = 0
            total_strength = 0.0
            
            for source in component_set:
                for target in component_set:
                    if target in self.component_connections[source]:
                        total_connections += 1
                        total_strength += self.information_flows.get((source, target), 0.0)
            
            if total_connections == 0:
                return 0.0
            
            # Simplified Phi calculation
            # Real IIT would involve much more complex calculations
            integration_density = total_strength / len(component_set)
            connectivity_ratio = total_connections / (len(component_set) * (len(component_set) - 1))
            
            phi = integration_density * connectivity_ratio * math.log(len(component_set))
            
            self.logger.debug(f"Computed Phi={phi:.3f} for component set {component_set}")
            return phi
            
        except Exception as e:
            self.logger.error(f"Error computing Phi: {e}")
            return 0.0
    
    def classify_consciousness_level(self, phi: float) -> ConsciousnessLevel:
        """Classify consciousness level based on Phi value"""
        if phi < 0.1:
            return ConsciousnessLevel.UNCONSCIOUS
        elif phi < 0.3:
            return ConsciousnessLevel.MINIMAL
        elif phi < 0.6:
            return ConsciousnessLevel.BASIC
        elif phi < 0.9:
            return ConsciousnessLevel.REFLECTIVE
        else:
            return ConsciousnessLevel.METACOGNITIVE
    
    def analyze_system_consciousness(self, active_components: Set[str]) -> Dict[str, Any]:
        """Analyze the consciousness level of the entire system"""
        phi = self.compute_phi(active_components)
        level = self.classify_consciousness_level(phi)
        
        return {
            'phi_value': phi,
            'consciousness_level': level,
            'active_components': list(active_components),
            'component_count': len(active_components),
            'timestamp': time.time()
        }


class AttentionSchemaTheory:
    """
    Implementation of Attention Schema Theory for self-awareness mechanisms.
    
    Maintains a model of the system's own attention processes and enables
    metacognitive awareness of attention allocation.
    """
    
    def __init__(self):
        self.logger = get_component_logger("AttentionSchema")
        self.current_attention: Optional[AttentionState] = None
        self.attention_history: deque = deque(maxlen=100)
        self.attention_model: Dict[str, float] = {}
        self.meta_attention_threshold = 0.5
        
    def update_attention_state(self, focus_target: str, strength: float, 
                             competing_targets: List[Tuple[str, float]] = None):
        """Update the current attention state"""
        if competing_targets is None:
            competing_targets = []
        
        # Calculate meta-attention (attention to attention itself)
        meta_attention = self._calculate_meta_attention(strength, competing_targets)
        
        new_state = AttentionState(
            focus_target=focus_target,
            attention_strength=strength,
            duration=0.0,
            competing_targets=competing_targets,
            meta_attention=meta_attention
        )
        
        # Update duration if same target
        if (self.current_attention and 
            self.current_attention.focus_target == focus_target):
            new_state.duration = self.current_attention.duration + 0.1
        
        self.current_attention = new_state
        self.attention_history.append(new_state)
        
        # Update attention model
        self._update_attention_model(new_state)
        
        self.logger.debug(f"Updated attention: {focus_target} (strength={strength:.2f})")
    
    def _calculate_meta_attention(self, strength: float, 
                                competing_targets: List[Tuple[str, float]]) -> float:
        """Calculate meta-attention level"""
        # Higher meta-attention when there's competition or uncertainty
        competition_factor = len(competing_targets) * 0.1
        uncertainty_factor = 1.0 - strength
        
        meta_attention = min(1.0, competition_factor + uncertainty_factor * 0.5)
        return meta_attention
    
    def _update_attention_model(self, state: AttentionState):
        """Update the internal model of attention patterns"""
        target = state.focus_target
        
        # Exponential moving average of attention patterns
        alpha = 0.1
        if target in self.attention_model:
            self.attention_model[target] = (
                alpha * state.attention_strength + 
                (1 - alpha) * self.attention_model[target]
            )
        else:
            self.attention_model[target] = state.attention_strength
    
    def get_attention_report(self) -> Dict[str, Any]:
        """Generate a report on current attention state and patterns"""
        if not self.current_attention:
            return {'status': 'no_attention_data'}
        
        # Analyze attention patterns
        recent_targets = [state.focus_target for state in list(self.attention_history)[-10:]]
        target_frequency = {}
        for target in recent_targets:
            target_frequency[target] = target_frequency.get(target, 0) + 1
        
        return {
            'current_focus': self.current_attention.focus_target,
            'attention_strength': self.current_attention.attention_strength,
            'meta_attention': self.current_attention.meta_attention,
            'focus_duration': self.current_attention.duration,
            'competing_targets': self.current_attention.competing_targets,
            'recent_patterns': target_frequency,
            'attention_model': self.attention_model.copy(),
            'is_self_aware': self.current_attention.meta_attention > self.meta_attention_threshold
        }


class HigherOrderThought:
    """
    Implementation of higher-order thought processes for metacognitive capabilities.
    
    Enables the system to think about its own thinking processes and maintain
    metacognitive awareness.
    """
    
    def __init__(self):
        self.logger = get_component_logger("HigherOrderThought")
        self.metacognitive_state = MetacognitiveState(
            self_model_accuracy=0.5,
            confidence_in_knowledge=0.5,
            learning_rate_estimate=0.1,
            cognitive_load=0.0
        )
        
        self.thought_hierarchy: Dict[int, List[str]] = defaultdict(list)
        self.max_order = 3  # Up to third-order thoughts
        self.reflection_cycles = 0
        
    def process_first_order_thought(self, thought: str, confidence: float) -> str:
        """Process a first-order thought (direct cognition)"""
        thought_id = f"T1_{len(self.thought_hierarchy[1])}"
        self.thought_hierarchy[1].append(thought)
        
        # Generate second-order thought about this thought
        second_order = self._generate_second_order_thought(thought, confidence)
        return second_order
    
    def _generate_second_order_thought(self, first_order: str, confidence: float) -> str:
        """Generate second-order thought (thinking about thinking)"""
        thought_id = f"T2_{len(self.thought_hierarchy[2])}"
        
        # Analyze the first-order thought
        analysis = {
            'certainty': confidence,
            'complexity': len(first_order.split()) / 10.0,
            'novelty': self._assess_novelty(first_order)
        }
        
        # Generate metacognitive assessment
        if confidence < 0.3:
            second_order = f"I am uncertain about: {first_order[:50]}..."
        elif analysis['complexity'] > 0.8:
            second_order = f"This is a complex thought requiring careful analysis: {first_order[:30]}..."
        else:
            second_order = f"I am processing: {first_order[:40]}..."
        
        self.thought_hierarchy[2].append(second_order)
        
        # Potentially generate third-order thought
        if self.reflection_cycles % 5 == 0:  # Every 5th cycle
            third_order = self._generate_third_order_thought(second_order)
            
        self.reflection_cycles += 1
        return second_order
    
    def _generate_third_order_thought(self, second_order: str) -> str:
        """Generate third-order thought (thinking about thinking about thinking)"""
        thought_id = f"T3_{len(self.thought_hierarchy[3])}"
        
        # Meta-metacognitive reflection
        third_order = f"I notice that I am reflecting on my own thought processes: {second_order[:30]}..."
        self.thought_hierarchy[3].append(third_order)
        
        # Update metacognitive state
        self._update_metacognitive_state()
        
        return third_order
    
    def _assess_novelty(self, thought: str) -> float:
        """Assess how novel a thought is compared to recent thoughts"""
        recent_thoughts = self.thought_hierarchy[1][-10:]  # Last 10 thoughts
        
        if not recent_thoughts:
            return 1.0
        
        # Simple novelty measure based on word overlap
        thought_words = set(thought.lower().split())
        
        max_similarity = 0.0
        for recent in recent_thoughts:
            recent_words = set(recent.lower().split())
            if len(thought_words) > 0 and len(recent_words) > 0:
                overlap = len(thought_words.intersection(recent_words))
                similarity = overlap / len(thought_words.union(recent_words))
                max_similarity = max(max_similarity, similarity)
        
        return 1.0 - max_similarity
    
    def _update_metacognitive_state(self):
        """Update the metacognitive state based on recent processing"""
        # Update self-model accuracy based on prediction success
        recent_confidence = []
        for thoughts in self.thought_hierarchy.values():
            if thoughts:
                # Simplified confidence extraction
                recent_confidence.append(0.7)  # Placeholder
        
        if recent_confidence:
            avg_confidence = sum(recent_confidence) / len(recent_confidence)
            self.metacognitive_state.confidence_in_knowledge = (
                0.9 * self.metacognitive_state.confidence_in_knowledge + 
                0.1 * avg_confidence
            )
        
        # Update cognitive load based on thought complexity
        total_thoughts = sum(len(thoughts) for thoughts in self.thought_hierarchy.values())
        self.metacognitive_state.cognitive_load = min(1.0, total_thoughts / 100.0)
        
        self.logger.debug(f"Updated metacognitive state: confidence={self.metacognitive_state.confidence_in_knowledge:.2f}")
    
    def get_metacognitive_report(self) -> Dict[str, Any]:
        """Generate a report on metacognitive processes"""
        return {
            'metacognitive_state': {
                'self_model_accuracy': self.metacognitive_state.self_model_accuracy,
                'confidence_in_knowledge': self.metacognitive_state.confidence_in_knowledge,
                'learning_rate_estimate': self.metacognitive_state.learning_rate_estimate,
                'cognitive_load': self.metacognitive_state.cognitive_load
            },
            'thought_counts': {
                order: len(thoughts) for order, thoughts in self.thought_hierarchy.items()
            },
            'reflection_cycles': self.reflection_cycles,
            'recent_thoughts': {
                order: thoughts[-3:] for order, thoughts in self.thought_hierarchy.items()
                if thoughts
            }
        }


class ConsciousnessOrchestrator:
    """
    Orchestrates all consciousness-inspired architectures to create a unified
    consciousness system for ObsidianOS.
    """
    
    def __init__(self):
        self.logger = get_component_logger("ConsciousnessOrchestrator")
        
        # Initialize all consciousness components
        self.global_workspace = GlobalWorkspaceTheory()
        self.iit = IntegratedInformationTheory()
        self.attention_schema = AttentionSchemaTheory()
        self.higher_order_thought = HigherOrderThought()
        
        # System state
        self.active_components: Set[str] = set()
        self.consciousness_metrics: Dict[str, Any] = {}
        self.last_update = time.time()
        
    async def initialize(self):
        """Initialize the consciousness system"""
        try:
            # Set up component connections for IIT
            components = ['sentinel', 'interpreter', 'architect', 'warden', 'chronicler', 'umbra']
            
            for i, comp1 in enumerate(components):
                for j, comp2 in enumerate(components):
                    if i != j:
                        # Simplified connection strength based on component relationships
                        strength = 0.5 + 0.3 * np.random.random()
                        self.iit.add_component_connection(comp1, comp2, strength)
            
            # Subscribe components to global workspace
            for component in components:
                self.global_workspace.subscribe_component(component, components)
            
            self.logger.info("Consciousness orchestrator initialized")
            
        except Exception as e:
            self.logger.error(f"Error initializing consciousness orchestrator: {e}")
    
    async def process_conscious_experience(self, component_id: str, experience_data: Any, 
                                        confidence: float) -> Dict[str, Any]:
        """Process a conscious experience through all consciousness architectures"""
        try:
            # Add component to active set
            self.active_components.add(component_id)
            
            # Process through higher-order thought
            thought_result = self.higher_order_thought.process_first_order_thought(
                str(experience_data), confidence
            )
            
            # Create global workspace content
            workspace_content = GlobalWorkspaceContent(
                content_id=f"{component_id}_{int(time.time())}",
                data=experience_data,
                source_component=component_id,
                activation_level=confidence,
                timestamp=time.time(),
                consciousness_level=ConsciousnessLevel.BASIC
            )
            
            # Broadcast to global workspace
            broadcast_success = await self.global_workspace.broadcast_to_workspace(workspace_content)
            
            # Update attention schema
            competing_targets = [(comp, 0.3) for comp in self.active_components if comp != component_id]
            self.attention_schema.update_attention_state(component_id, confidence, competing_targets)
            
            # Compute consciousness metrics
            consciousness_analysis = self.iit.analyze_system_consciousness(self.active_components)
            
            # Update system metrics
            self.consciousness_metrics = {
                'phi_value': consciousness_analysis['phi_value'],
                'consciousness_level': consciousness_analysis['consciousness_level'],
                'attention_report': self.attention_schema.get_attention_report(),
                'metacognitive_report': self.higher_order_thought.get_metacognitive_report(),
                'workspace_size': len(self.global_workspace.get_current_workspace_state()),
                'active_components': list(self.active_components),
                'timestamp': time.time()
            }
            
            self.logger.debug(f"Processed conscious experience from {component_id}")
            
            return {
                'success': True,
                'thought_result': thought_result,
                'broadcast_success': broadcast_success,
                'consciousness_metrics': self.consciousness_metrics
            }
            
        except Exception as e:
            self.logger.error(f"Error processing conscious experience: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_consciousness_state(self) -> Dict[str, Any]:
        """Get the current state of the consciousness system"""
        return {
            'consciousness_metrics': self.consciousness_metrics,
            'workspace_contents': len(self.global_workspace.get_current_workspace_state()),
            'active_components': list(self.active_components),
            'system_phi': self.consciousness_metrics.get('phi_value', 0.0),
            'consciousness_level': self.consciousness_metrics.get('consciousness_level', ConsciousnessLevel.UNCONSCIOUS),
            'last_update': self.last_update
        }
    
    async def shutdown(self):
        """Shutdown the consciousness system"""
        try:
            self.active_components.clear()
            self.consciousness_metrics.clear()
            self.logger.info("Consciousness orchestrator shutdown complete")
        except Exception as e:
            self.logger.error(f"Error during consciousness shutdown: {e}")


# Factory function for easy instantiation
def create_consciousness_system() -> ConsciousnessOrchestrator:
    """Create and return a new consciousness orchestrator"""
    return ConsciousnessOrchestrator()