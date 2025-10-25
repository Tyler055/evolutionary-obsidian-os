"""
Advanced Cognitive Architectures and AGI Research for ObsidianOS

This module implements advanced cognitive architectures including:
- Cognitive architectures like SOAR or ACT-R for human-like reasoning
- Unified theories of cognition for general intelligence
- Developmental AI systems that learn and grow over time
- Theory of mind capabilities for understanding other agents

Requirements: 1.1, 4.1, 4.2, 4.4
"""

import asyncio
import numpy as np
import random
from typing import Dict, List, Optional, Tuple, Any, Set, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from abc import ABC, abstractmethod
import copy
import time
import json
from collections import defaultdict, deque
import math

from obsidian_os.utils.logging import get_component_logger


class CognitiveState(Enum):
    """States of cognitive processing"""
    PERCEIVING = "perceiving"
    THINKING = "thinking"
    DECIDING = "deciding"
    ACTING = "acting"
    LEARNING = "learning"
    REFLECTING = "reflecting"


class MemoryType(Enum):
    """Types of memory in cognitive architecture"""
    WORKING = "working"
    DECLARATIVE = "declarative"
    PROCEDURAL = "procedural"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"


@dataclass
class CognitiveElement:
    """Base class for cognitive elements"""
    element_id: str
    element_type: str
    activation: float = 0.0
    timestamp: float = 0.0
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()


@dataclass
class Chunk(CognitiveElement):
    """Declarative memory chunk (ACT-R style)"""
    slots: Dict[str, Any] = field(default_factory=dict)
    base_activation: float = 0.0
    references: int = 0
    creation_time: float = 0.0
    
    def __post_init__(self):
        super().__post_init__()
        if self.creation_time == 0.0:
            self.creation_time = time.time()


@dataclass
class Production(CognitiveElement):
    """Production rule (SOAR/ACT-R style)"""
    conditions: List[Dict] = field(default_factory=list)
    actions: List[Dict] = field(default_factory=list)
    utility: float = 0.0
    success_count: int = 0
    failure_count: int = 0
    
    def get_success_rate(self) -> float:
        """Calculate success rate of this production"""
        total = self.success_count + self.failure_count
        return self.success_count / total if total > 0 else 0.5


@dataclass
class Goal:
    """Goal representation"""
    goal_id: str
    description: str
    priority: float = 1.0
    status: str = "active"  # active, achieved, failed, suspended
    subgoals: List['Goal'] = field(default_factory=list)
    parent_goal: Optional['Goal'] = None
    creation_time: float = 0.0
    
    def __post_init__(self):
        if self.creation_time == 0.0:
            self.creation_time = time.time()


@dataclass
class Belief:
    """Belief about the world or other agents"""
    belief_id: str
    content: str
    confidence: float = 0.5
    source: str = "unknown"
    evidence: List[str] = field(default_factory=list)
    timestamp: float = 0.0
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()


class SOARArchitecture:
    """
    SOAR-inspired cognitive architecture.
    
    Implements the SOAR cognitive architecture with working memory,
    production rules, and goal-driven problem solving.
    """
    
    def __init__(self):
        self.logger = get_component_logger("SOARArchitecture")
        
        # Memory systems
        self.working_memory: Dict[str, Any] = {}
        self.production_memory: List[Production] = []
        self.goal_stack: List[Goal] = []
        
        # Processing state
        self.current_state = CognitiveState.PERCEIVING
        self.cycle_count = 0
        self.decision_cycle_time = 0.1  # seconds
        
        # Learning parameters
        self.learning_enabled = True
        self.chunk_learning = True
        self.production_learning = True
        
        # Performance tracking
        self.performance_history: List[Dict] = []
        
    def initialize_architecture(self):
        """Initialize the SOAR architecture with basic knowledge"""
        try:
            # Add basic productions
            self._add_basic_productions()
            
            # Initialize working memory with basic elements
            self.working_memory = {
                'state': 'initial',
                'cycle': 0,
                'goals': [],
                'perceptions': {},
                'actions': []
            }
            
            self.logger.info("SOAR architecture initialized")
            
        except Exception as e:
            self.logger.error(f"Error initializing SOAR: {e}")
    
    def _add_basic_productions(self):
        """Add basic production rules"""
        # Problem-solving productions
        problem_solving = Production(
            element_id="solve_problem",
            element_type="production",
            conditions=[
                {'type': 'goal', 'attribute': 'type', 'value': 'problem'},
                {'type': 'state', 'attribute': 'status', 'value': 'unsolved'}
            ],
            actions=[
                {'type': 'create_subgoal', 'goal_type': 'analyze'},
                {'type': 'update_state', 'attribute': 'status', 'value': 'analyzing'}
            ],
            utility=0.8
        )
        self.production_memory.append(problem_solving)
        
        # Learning production
        learning_prod = Production(
            element_id="learn_from_success",
            element_type="production",
            conditions=[
                {'type': 'result', 'attribute': 'status', 'value': 'success'},
                {'type': 'action', 'attribute': 'type', 'value': 'any'}
            ],
            actions=[
                {'type': 'strengthen_production', 'target': 'last_used'},
                {'type': 'create_chunk', 'content': 'success_pattern'}
            ],
            utility=0.9
        )
        self.production_memory.append(learning_prod)
    
    def perceive(self, perceptions: Dict[str, Any]):
        """Process perceptual input"""
        try:
            self.working_memory['perceptions'] = perceptions
            self.working_memory['cycle'] = self.cycle_count
            
            # Update state
            self.current_state = CognitiveState.THINKING
            
            self.logger.debug(f"Perceived: {list(perceptions.keys())}")
            
        except Exception as e:
            self.logger.error(f"Error in perception: {e}")
    
    def decision_cycle(self) -> Dict[str, Any]:
        """Execute one decision cycle"""
        try:
            cycle_start = time.time()
            
            # Elaborate working memory
            self._elaborate()
            
            # Decide on action
            action = self._decide()
            
            # Apply action
            result = self._apply_action(action)
            
            # Learn from experience
            if self.learning_enabled:
                self._learn_from_cycle(action, result)
            
            self.cycle_count += 1
            cycle_time = time.time() - cycle_start
            
            # Track performance
            performance = {
                'cycle': self.cycle_count,
                'cycle_time': cycle_time,
                'action': action,
                'result': result,
                'working_memory_size': len(self.working_memory),
                'production_count': len(self.production_memory)
            }
            self.performance_history.append(performance)
            
            return performance
            
        except Exception as e:
            self.logger.error(f"Error in decision cycle: {e}")
            return {'error': str(e)}
    
    def _elaborate(self):
        """Elaborate working memory using production rules"""
        try:
            fired_productions = []
            
            for production in self.production_memory:
                if self._match_conditions(production.conditions):
                    # Fire production
                    self._execute_actions(production.actions)
                    fired_productions.append(production.element_id)
                    production.activation += 0.1
            
            self.working_memory['fired_productions'] = fired_productions
            
        except Exception as e:
            self.logger.debug(f"Error in elaboration: {e}")
    
    def _match_conditions(self, conditions: List[Dict]) -> bool:
        """Check if conditions match current working memory"""
        try:
            for condition in conditions:
                cond_type = condition.get('type')
                attribute = condition.get('attribute')
                value = condition.get('value')
                
                if cond_type in self.working_memory:
                    wm_element = self.working_memory[cond_type]
                    
                    if isinstance(wm_element, dict):
                        if attribute not in wm_element or wm_element[attribute] != value:
                            return False
                    elif wm_element != value:
                        return False
                else:
                    return False
            
            return True
            
        except Exception as e:
            self.logger.debug(f"Error matching conditions: {e}")
            return False
    
    def _execute_actions(self, actions: List[Dict]):
        """Execute production actions"""
        try:
            for action in actions:
                action_type = action.get('type')
                
                if action_type == 'update_state':
                    attribute = action.get('attribute')
                    value = action.get('value')
                    if 'state' not in self.working_memory:
                        self.working_memory['state'] = {}
                    self.working_memory['state'][attribute] = value
                
                elif action_type == 'create_subgoal':
                    goal_type = action.get('goal_type')
                    subgoal = Goal(
                        goal_id=f"subgoal_{len(self.goal_stack)}",
                        description=f"Subgoal of type {goal_type}",
                        priority=0.8
                    )
                    self.goal_stack.append(subgoal)
                
                elif action_type == 'add_to_memory':
                    key = action.get('key')
                    value = action.get('value')
                    self.working_memory[key] = value
            
        except Exception as e:
            self.logger.debug(f"Error executing actions: {e}")
    
    def _decide(self) -> Dict[str, Any]:
        """Decide on next action"""
        try:
            # Simple decision making based on current goals
            if self.goal_stack:
                current_goal = self.goal_stack[-1]  # Top of stack
                
                return {
                    'type': 'pursue_goal',
                    'goal_id': current_goal.goal_id,
                    'description': current_goal.description
                }
            else:
                return {
                    'type': 'wait',
                    'description': 'No active goals'
                }
                
        except Exception as e:
            self.logger.debug(f"Error in decision: {e}")
            return {'type': 'error', 'description': str(e)}
    
    def _apply_action(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Apply the decided action"""
        try:
            action_type = action.get('type')
            
            if action_type == 'pursue_goal':
                # Simulate goal pursuit
                success_prob = random.uniform(0.3, 0.8)
                success = random.random() < success_prob
                
                if success and self.goal_stack:
                    completed_goal = self.goal_stack.pop()
                    return {'status': 'success', 'completed_goal': completed_goal.goal_id}
                else:
                    return {'status': 'in_progress'}
            
            elif action_type == 'wait':
                return {'status': 'waiting'}
            
            else:
                return {'status': 'unknown_action'}
                
        except Exception as e:
            self.logger.debug(f"Error applying action: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _learn_from_cycle(self, action: Dict[str, Any], result: Dict[str, Any]):
        """Learn from the current cycle"""
        try:
            if self.production_learning:
                # Update production utilities based on results
                fired_productions = self.working_memory.get('fired_productions', [])
                
                for prod_id in fired_productions:
                    production = next((p for p in self.production_memory if p.element_id == prod_id), None)
                    if production:
                        if result.get('status') == 'success':
                            production.success_count += 1
                            production.utility += 0.01
                        else:
                            production.failure_count += 1
                            production.utility -= 0.005
                        
                        # Keep utility in bounds
                        production.utility = max(0.0, min(1.0, production.utility))
            
        except Exception as e:
            self.logger.debug(f"Error in learning: {e}")
    
    async def run_problem_solving(self, problem: Dict[str, Any], max_cycles: int = 100) -> Dict[str, Any]:
        """Run problem-solving process"""
        try:
            # Create initial goal
            problem_goal = Goal(
                goal_id="main_problem",
                description=problem.get('description', 'Solve problem'),
                priority=1.0
            )
            self.goal_stack.append(problem_goal)
            
            # Add problem to working memory
            self.working_memory['problem'] = problem
            
            cycles_run = 0
            
            for cycle in range(max_cycles):
                performance = self.decision_cycle()
                cycles_run += 1
                
                # Check if problem is solved
                if not self.goal_stack:  # All goals completed
                    break
                
                # Small delay between cycles
                await asyncio.sleep(0.001)
            
            return {
                'cycles_run': cycles_run,
                'goals_remaining': len(self.goal_stack),
                'problem_solved': len(self.goal_stack) == 0,
                'final_state': self.working_memory.get('state', {}),
                'performance_summary': self._summarize_performance()
            }
            
        except Exception as e:
            self.logger.error(f"Error in problem solving: {e}")
            return {'error': str(e)}
    
    def _summarize_performance(self) -> Dict[str, Any]:
        """Summarize performance metrics"""
        if not self.performance_history:
            return {}
        
        cycle_times = [p.get('cycle_time', 0) for p in self.performance_history]
        
        return {
            'total_cycles': len(self.performance_history),
            'average_cycle_time': np.mean(cycle_times),
            'total_time': sum(cycle_times),
            'productions_learned': len(self.production_memory)
        }


class ACTRArchitecture:
    """
    ACT-R inspired cognitive architecture.
    
    Implements key aspects of ACT-R including declarative memory,
    procedural memory, and activation-based processing.
    """
    
    def __init__(self):
        self.logger = get_component_logger("ACTRArchitecture")
        
        # Memory systems
        self.declarative_memory: List[Chunk] = []
        self.procedural_memory: List[Production] = []
        self.working_memory: Dict[str, Any] = {}
        
        # ACT-R parameters
        self.base_activation = 0.0
        self.activation_noise = 0.25
        self.retrieval_threshold = -0.5
        self.decay_rate = 0.5
        self.mismatch_penalty = 1.0
        
        # Processing buffers
        self.goal_buffer: Optional[Chunk] = None
        self.retrieval_buffer: Optional[Chunk] = None
        self.imaginal_buffer: Optional[Chunk] = None
        
        # Learning parameters
        self.learning_rate = 0.5
        self.optimized_learning = True
        
    def initialize_architecture(self):
        """Initialize ACT-R architecture"""
        try:
            # Add basic chunks to declarative memory
            self._add_basic_chunks()
            
            # Add basic productions
            self._add_basic_productions()
            
            # Initialize buffers
            self.goal_buffer = None
            self.retrieval_buffer = None
            self.imaginal_buffer = None
            
            self.logger.info("ACT-R architecture initialized")
            
        except Exception as e:
            self.logger.error(f"Error initializing ACT-R: {e}")
    
    def _add_basic_chunks(self):
        """Add basic chunks to declarative memory"""
        # Basic fact chunks
        fact1 = Chunk(
            element_id="fact_1",
            element_type="fact",
            slots={'subject': 'water', 'property': 'boils', 'value': '100C'},
            base_activation=1.0
        )
        self.declarative_memory.append(fact1)
        
        fact2 = Chunk(
            element_id="fact_2",
            element_type="fact",
            slots={'subject': 'ice', 'property': 'melts', 'value': '0C'},
            base_activation=1.0
        )
        self.declarative_memory.append(fact2)
    
    def _add_basic_productions(self):
        """Add basic productions to procedural memory"""
        # Retrieval production
        retrieve_prod = Production(
            element_id="retrieve_fact",
            element_type="production",
            conditions=[
                {'buffer': 'goal', 'slot': 'task', 'value': 'retrieve'},
                {'buffer': 'goal', 'slot': 'subject', 'value': '?subject'}
            ],
            actions=[
                {'action': 'retrieve', 'subject': '?subject'},
                {'action': 'set_goal', 'slot': 'task', 'value': 'wait_retrieval'}
            ],
            utility=1.0
        )
        self.procedural_memory.append(retrieve_prod)
    
    def calculate_activation(self, chunk: Chunk, retrieval_cues: Dict[str, Any] = None) -> float:
        """Calculate activation of a chunk"""
        try:
            # Base activation
            activation = chunk.base_activation
            
            # Decay based on time since creation and references
            current_time = time.time()
            age = current_time - chunk.creation_time
            
            if chunk.references > 0:
                # ACT-R activation equation (simplified)
                activation += math.log(chunk.references) - self.decay_rate * math.log(age + 1)
            
            # Spreading activation from retrieval cues
            if retrieval_cues:
                for cue_slot, cue_value in retrieval_cues.items():
                    if cue_slot in chunk.slots and chunk.slots[cue_slot] == cue_value:
                        activation += 0.5  # Spreading activation boost
                    elif cue_slot in chunk.slots:
                        # Mismatch penalty
                        activation -= self.mismatch_penalty
            
            # Add noise
            if self.activation_noise > 0:
                noise = np.random.normal(0, self.activation_noise)
                activation += noise
            
            return activation
            
        except Exception as e:
            self.logger.debug(f"Error calculating activation: {e}")
            return -float('inf')
    
    def retrieve_chunk(self, retrieval_cues: Dict[str, Any]) -> Optional[Chunk]:
        """Retrieve chunk from declarative memory"""
        try:
            best_chunk = None
            best_activation = self.retrieval_threshold
            
            for chunk in self.declarative_memory:
                activation = self.calculate_activation(chunk, retrieval_cues)
                
                if activation > best_activation:
                    best_activation = activation
                    best_chunk = chunk
            
            if best_chunk:
                # Update references for learning
                best_chunk.references += 1
                self.logger.debug(f"Retrieved chunk: {best_chunk.element_id}")
            
            return best_chunk
            
        except Exception as e:
            self.logger.error(f"Error retrieving chunk: {e}")
            return None
    
    def production_cycle(self) -> Dict[str, Any]:
        """Execute one production cycle"""
        try:
            # Find matching productions
            matching_productions = []
            
            for production in self.procedural_memory:
                if self._match_production_conditions(production):
                    utility = production.utility + np.random.normal(0, 0.1)  # Utility noise
                    matching_productions.append((production, utility))
            
            if not matching_productions:
                return {'status': 'no_match', 'fired_production': None}
            
            # Select production with highest utility
            best_production, best_utility = max(matching_productions, key=lambda x: x[1])
            
            # Execute production actions
            result = self._execute_production_actions(best_production)
            
            # Update production utility based on success
            if result.get('success', False):
                best_production.success_count += 1
                if self.optimized_learning:
                    best_production.utility += self.learning_rate * (1 - best_production.utility)
            else:
                best_production.failure_count += 1
                if self.optimized_learning:
                    best_production.utility -= self.learning_rate * best_production.utility
            
            return {
                'status': 'fired',
                'fired_production': best_production.element_id,
                'utility': best_utility,
                'result': result
            }
            
        except Exception as e:
            self.logger.error(f"Error in production cycle: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _match_production_conditions(self, production: Production) -> bool:
        """Check if production conditions match current buffer states"""
        try:
            for condition in production.conditions:
                buffer_name = condition.get('buffer')
                slot = condition.get('slot')
                value = condition.get('value')
                
                # Get buffer content
                buffer_chunk = None
                if buffer_name == 'goal':
                    buffer_chunk = self.goal_buffer
                elif buffer_name == 'retrieval':
                    buffer_chunk = self.retrieval_buffer
                elif buffer_name == 'imaginal':
                    buffer_chunk = self.imaginal_buffer
                
                if not buffer_chunk:
                    return False
                
                # Check slot-value match
                if slot in buffer_chunk.slots:
                    chunk_value = buffer_chunk.slots[slot]
                    if value.startswith('?'):  # Variable
                        continue  # Variables always match
                    elif chunk_value != value:
                        return False
                else:
                    return False
            
            return True
            
        except Exception as e:
            self.logger.debug(f"Error matching production conditions: {e}")
            return False
    
    def _execute_production_actions(self, production: Production) -> Dict[str, Any]:
        """Execute production actions"""
        try:
            success = True
            
            for action in production.actions:
                action_type = action.get('action')
                
                if action_type == 'retrieve':
                    subject = action.get('subject')
                    if subject.startswith('?') and self.goal_buffer:
                        # Get variable value from goal buffer
                        var_name = subject[1:]  # Remove '?'
                        if var_name in self.goal_buffer.slots:
                            subject = self.goal_buffer.slots[var_name]
                    
                    # Perform retrieval
                    retrieved_chunk = self.retrieve_chunk({'subject': subject})
                    self.retrieval_buffer = retrieved_chunk
                    
                    if not retrieved_chunk:
                        success = False
                
                elif action_type == 'set_goal':
                    slot = action.get('slot')
                    value = action.get('value')
                    
                    if self.goal_buffer:
                        self.goal_buffer.slots[slot] = value
                
                elif action_type == 'create_chunk':
                    chunk_type = action.get('type', 'generic')
                    slots = action.get('slots', {})
                    
                    new_chunk = Chunk(
                        element_id=f"chunk_{len(self.declarative_memory)}",
                        element_type=chunk_type,
                        slots=slots.copy(),
                        base_activation=0.5
                    )
                    
                    self.declarative_memory.append(new_chunk)
            
            return {'success': success}
            
        except Exception as e:
            self.logger.debug(f"Error executing production actions: {e}")
            return {'success': False, 'error': str(e)}
    
    async def solve_task(self, task: Dict[str, Any], max_cycles: int = 50) -> Dict[str, Any]:
        """Solve a cognitive task using ACT-R"""
        try:
            # Set up goal buffer with task
            self.goal_buffer = Chunk(
                element_id="task_goal",
                element_type="goal",
                slots=task.copy()
            )
            
            cycles_run = 0
            results = []
            
            for cycle in range(max_cycles):
                cycle_result = self.production_cycle()
                results.append(cycle_result)
                cycles_run += 1
                
                # Check for completion
                if (self.goal_buffer and 
                    self.goal_buffer.slots.get('task') == 'completed'):
                    break
                
                # Small delay
                await asyncio.sleep(0.001)
            
            return {
                'cycles_run': cycles_run,
                'task_completed': (self.goal_buffer and 
                                 self.goal_buffer.slots.get('task') == 'completed'),
                'final_goal_state': self.goal_buffer.slots if self.goal_buffer else {},
                'retrieval_result': self.retrieval_buffer.slots if self.retrieval_buffer else None,
                'cycle_results': results
            }
            
        except Exception as e:
            self.logger.error(f"Error solving task: {e}")
            return {'error': str(e)}


class TheoryOfMind:
    """
    Theory of Mind capabilities for understanding other agents.
    
    Implements mechanisms for modeling other agents' beliefs, desires,
    and intentions.
    """
    
    def __init__(self):
        self.logger = get_component_logger("TheoryOfMind")
        
        # Agent models
        self.agent_models: Dict[str, Dict] = {}
        self.self_model: Dict[str, Any] = {}
        
        # Belief tracking
        self.beliefs_about_agents: Dict[str, List[Belief]] = defaultdict(list)
        self.agent_goals: Dict[str, List[Goal]] = defaultdict(list)
        
        # Interaction history
        self.interaction_history: List[Dict] = []
        
        # ToM parameters
        self.belief_confidence_threshold = 0.6
        self.intention_prediction_window = 10  # steps
        
    def initialize_theory_of_mind(self):
        """Initialize Theory of Mind system"""
        try:
            # Initialize self-model
            self.self_model = {
                'agent_id': 'self',
                'capabilities': ['reasoning', 'learning', 'communication'],
                'goals': [],
                'beliefs': [],
                'personality': {
                    'openness': 0.7,
                    'conscientiousness': 0.8,
                    'extraversion': 0.5,
                    'agreeableness': 0.6,
                    'neuroticism': 0.3
                }
            }
            
            self.logger.info("Theory of Mind system initialized")
            
        except Exception as e:
            self.logger.error(f"Error initializing ToM: {e}")
    
    def observe_agent_behavior(self, agent_id: str, behavior: Dict[str, Any]):
        """Observe and record agent behavior"""
        try:
            # Initialize agent model if new
            if agent_id not in self.agent_models:
                self.agent_models[agent_id] = {
                    'agent_id': agent_id,
                    'observed_behaviors': [],
                    'inferred_goals': [],
                    'inferred_beliefs': [],
                    'personality_traits': {},
                    'interaction_count': 0
                }
            
            agent_model = self.agent_models[agent_id]
            
            # Record behavior
            behavior_record = {
                'timestamp': time.time(),
                'action': behavior.get('action'),
                'context': behavior.get('context', {}),
                'outcome': behavior.get('outcome'),
                'emotional_state': behavior.get('emotional_state')
            }
            
            agent_model['observed_behaviors'].append(behavior_record)
            agent_model['interaction_count'] += 1
            
            # Infer mental states from behavior
            self._infer_mental_states(agent_id, behavior_record)
            
            # Update interaction history
            self.interaction_history.append({
                'agent_id': agent_id,
                'behavior': behavior_record,
                'timestamp': time.time()
            })
            
            self.logger.debug(f"Observed behavior from {agent_id}: {behavior.get('action')}")
            
        except Exception as e:
            self.logger.error(f"Error observing agent behavior: {e}")
    
    def _infer_mental_states(self, agent_id: str, behavior: Dict[str, Any]):
        """Infer mental states from observed behavior"""
        try:
            action = behavior.get('action')
            context = behavior.get('context', {})
            outcome = behavior.get('outcome')
            
            # Infer goals from actions
            inferred_goal = self._infer_goal_from_action(action, context, outcome)
            if inferred_goal:
                self.agent_goals[agent_id].append(inferred_goal)
            
            # Infer beliefs from actions and context
            inferred_beliefs = self._infer_beliefs_from_behavior(action, context, outcome)
            for belief in inferred_beliefs:
                self.beliefs_about_agents[agent_id].append(belief)
            
            # Update personality model
            self._update_personality_model(agent_id, behavior)
            
        except Exception as e:
            self.logger.debug(f"Error inferring mental states: {e}")
    
    def _infer_goal_from_action(self, action: str, context: Dict, outcome: Any) -> Optional[Goal]:
        """Infer goal from observed action"""
        try:
            # Simple goal inference based on action patterns
            if action == 'search':
                return Goal(
                    goal_id=f"search_goal_{time.time()}",
                    description=f"Find {context.get('target', 'something')}",
                    priority=0.7
                )
            elif action == 'communicate':
                return Goal(
                    goal_id=f"comm_goal_{time.time()}",
                    description="Share information or request help",
                    priority=0.6
                )
            elif action == 'avoid':
                return Goal(
                    goal_id=f"avoid_goal_{time.time()}",
                    description=f"Avoid {context.get('threat', 'danger')}",
                    priority=0.9
                )
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error inferring goal: {e}")
            return None
    
    def _infer_beliefs_from_behavior(self, action: str, context: Dict, outcome: Any) -> List[Belief]:
        """Infer beliefs from behavior"""
        try:
            beliefs = []
            
            # Infer beliefs about world state
            if action == 'search' and outcome == 'success':
                belief = Belief(
                    belief_id=f"belief_{time.time()}",
                    content=f"Target {context.get('target')} exists in {context.get('location')}",
                    confidence=0.8,
                    source="observed_success"
                )
                beliefs.append(belief)
            
            elif action == 'avoid' and context.get('threat'):
                belief = Belief(
                    belief_id=f"belief_{time.time()}",
                    content=f"{context.get('threat')} is dangerous",
                    confidence=0.7,
                    source="observed_avoidance"
                )
                beliefs.append(belief)
            
            return beliefs
            
        except Exception as e:
            self.logger.debug(f"Error inferring beliefs: {e}")
            return []
    
    def _update_personality_model(self, agent_id: str, behavior: Dict[str, Any]):
        """Update personality model based on behavior"""
        try:
            agent_model = self.agent_models[agent_id]
            personality = agent_model.get('personality_traits', {})
            
            action = behavior.get('action')
            emotional_state = behavior.get('emotional_state')
            
            # Update personality traits based on behavior patterns
            if action == 'help':
                personality['agreeableness'] = personality.get('agreeableness', 0.5) + 0.1
            elif action == 'compete':
                personality['agreeableness'] = personality.get('agreeableness', 0.5) - 0.05
            
            if action == 'explore':
                personality['openness'] = personality.get('openness', 0.5) + 0.1
            
            if emotional_state == 'anxious':
                personality['neuroticism'] = personality.get('neuroticism', 0.5) + 0.1
            elif emotional_state == 'calm':
                personality['neuroticism'] = personality.get('neuroticism', 0.5) - 0.05
            
            # Keep traits in bounds [0, 1]
            for trait in personality:
                personality[trait] = max(0.0, min(1.0, personality[trait]))
            
            agent_model['personality_traits'] = personality
            
        except Exception as e:
            self.logger.debug(f"Error updating personality model: {e}")
    
    def predict_agent_behavior(self, agent_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Predict agent behavior based on mental model"""
        try:
            if agent_id not in self.agent_models:
                return {'prediction': 'unknown', 'confidence': 0.0}
            
            agent_model = self.agent_models[agent_id]
            
            # Get recent goals and beliefs
            recent_goals = self.agent_goals[agent_id][-3:] if self.agent_goals[agent_id] else []
            recent_beliefs = self.beliefs_about_agents[agent_id][-5:] if self.beliefs_about_agents[agent_id] else []
            
            # Simple behavior prediction based on goals and personality
            personality = agent_model.get('personality_traits', {})
            
            # Predict most likely action
            if recent_goals:
                latest_goal = recent_goals[-1]
                
                if 'search' in latest_goal.description.lower():
                    prediction = 'continue_searching'
                    confidence = 0.7
                elif 'avoid' in latest_goal.description.lower():
                    prediction = 'maintain_distance'
                    confidence = 0.8
                elif 'communicate' in latest_goal.description.lower():
                    prediction = 'attempt_communication'
                    confidence = 0.6
                else:
                    prediction = 'goal_directed_action'
                    confidence = 0.5
            else:
                # Predict based on personality
                if personality.get('openness', 0.5) > 0.7:
                    prediction = 'explore'
                    confidence = 0.4
                elif personality.get('agreeableness', 0.5) > 0.7:
                    prediction = 'cooperative_behavior'
                    confidence = 0.4
                else:
                    prediction = 'routine_behavior'
                    confidence = 0.3
            
            # Adjust confidence based on observation history
            observation_count = len(agent_model.get('observed_behaviors', []))
            confidence_boost = min(0.3, observation_count * 0.05)
            confidence = min(1.0, confidence + confidence_boost)
            
            return {
                'prediction': prediction,
                'confidence': confidence,
                'reasoning': f"Based on {len(recent_goals)} recent goals and personality traits",
                'alternative_predictions': self._generate_alternative_predictions(agent_model)
            }
            
        except Exception as e:
            self.logger.error(f"Error predicting agent behavior: {e}")
            return {'prediction': 'error', 'confidence': 0.0}
    
    def _generate_alternative_predictions(self, agent_model: Dict) -> List[Dict]:
        """Generate alternative behavior predictions"""
        try:
            alternatives = []
            personality = agent_model.get('personality_traits', {})
            
            # Generate alternatives based on personality dimensions
            if personality.get('extraversion', 0.5) > 0.6:
                alternatives.append({'action': 'social_interaction', 'probability': 0.3})
            
            if personality.get('conscientiousness', 0.5) > 0.6:
                alternatives.append({'action': 'task_completion', 'probability': 0.4})
            
            if personality.get('neuroticism', 0.5) > 0.6:
                alternatives.append({'action': 'cautious_behavior', 'probability': 0.2})
            
            return alternatives
            
        except Exception as e:
            self.logger.debug(f"Error generating alternatives: {e}")
            return []
    
    def get_agent_mental_model(self, agent_id: str) -> Dict[str, Any]:
        """Get complete mental model of an agent"""
        try:
            if agent_id not in self.agent_models:
                return {'error': 'Agent not found'}
            
            agent_model = self.agent_models[agent_id]
            
            return {
                'agent_id': agent_id,
                'interaction_count': agent_model.get('interaction_count', 0),
                'personality_traits': agent_model.get('personality_traits', {}),
                'recent_goals': self.agent_goals[agent_id][-5:],
                'recent_beliefs': [b.__dict__ for b in self.beliefs_about_agents[agent_id][-5:]],
                'behavior_patterns': self._analyze_behavior_patterns(agent_id),
                'predictability_score': self._calculate_predictability(agent_id)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting mental model: {e}")
            return {'error': str(e)}
    
    def _analyze_behavior_patterns(self, agent_id: str) -> Dict[str, Any]:
        """Analyze behavior patterns of an agent"""
        try:
            if agent_id not in self.agent_models:
                return {}
            
            behaviors = self.agent_models[agent_id].get('observed_behaviors', [])
            
            if not behaviors:
                return {}
            
            # Count action frequencies
            action_counts = defaultdict(int)
            for behavior in behaviors:
                action = behavior.get('action')
                if action:
                    action_counts[action] += 1
            
            total_actions = len(behaviors)
            action_frequencies = {
                action: count / total_actions 
                for action, count in action_counts.items()
            }
            
            # Find most common action
            most_common_action = max(action_frequencies.items(), key=lambda x: x[1]) if action_frequencies else None
            
            return {
                'action_frequencies': action_frequencies,
                'most_common_action': most_common_action[0] if most_common_action else None,
                'behavioral_diversity': len(action_counts),
                'total_observations': total_actions
            }
            
        except Exception as e:
            self.logger.debug(f"Error analyzing behavior patterns: {e}")
            return {}
    
    def _calculate_predictability(self, agent_id: str) -> float:
        """Calculate how predictable an agent's behavior is"""
        try:
            patterns = self._analyze_behavior_patterns(agent_id)
            
            if not patterns or not patterns.get('action_frequencies'):
                return 0.0
            
            # Calculate entropy of action distribution
            frequencies = list(patterns['action_frequencies'].values())
            entropy = -sum(f * math.log2(f) for f in frequencies if f > 0)
            
            # Normalize entropy to [0, 1] scale (higher = more predictable)
            max_entropy = math.log2(len(frequencies)) if len(frequencies) > 1 else 1
            normalized_entropy = entropy / max_entropy if max_entropy > 0 else 0
            
            # Predictability is inverse of normalized entropy
            predictability = 1.0 - normalized_entropy
            
            return predictability
            
        except Exception as e:
            self.logger.debug(f"Error calculating predictability: {e}")
            return 0.0


# Factory functions for easy instantiation
def create_soar_architecture() -> SOARArchitecture:
    """Create and return a new SOAR architecture"""
    return SOARArchitecture()


def create_actr_architecture() -> ACTRArchitecture:
    """Create and return a new ACT-R architecture"""
    return ACTRArchitecture()


def create_theory_of_mind_system() -> TheoryOfMind:
    """Create and return a new Theory of Mind system"""
    return TheoryOfMind()