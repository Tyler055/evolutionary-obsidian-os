"""
Advanced Reinforcement Learning and Multi-Agent Systems for ObsidianOS.

Implements multi-agent reinforcement learning for component coordination,
hierarchical reinforcement learning, curiosity-driven exploration, and
cooperative/competitive learning between AI components.
"""

import asyncio
import json
import time
import uuid
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set
from concurrent.futures import ThreadPoolExecutor
import threading
import statistics

from obsidian_os.core.evolution_pipeline import (
    SandboxedEnvironment, ModelCandidate, SafetyConstraint
)
from obsidian_os.utils.logging import get_component_logger


class RLAlgorithm(Enum):
    """Reinforcement learning algorithm types."""
    PPO = "ppo"  # Proximal Policy Optimization
    SAC = "sac"  # Soft Actor-Critic
    TD3 = "td3"  # Twin Delayed Deep Deterministic Policy Gradient
    A3C = "a3c"  # Asynchronous Advantage Actor-Critic
    RAINBOW_DQN = "rainbow_dqn"  # Rainbow Deep Q-Network
    MADDPG = "maddpg"  # Multi-Agent Deep Deterministic Policy Gradient


class MultiAgentLearningType(Enum):
    """Multi-agent learning paradigms."""
    COOPERATIVE = "cooperative"
    COMPETITIVE = "competitive"
    MIXED_MOTIVE = "mixed_motive"
    SELF_PLAY = "self_play"
    POPULATION_BASED = "population_based"


class HierarchicalLevel(Enum):
    """Hierarchical reinforcement learning levels."""
    HIGH_LEVEL = "high_level"  # Strategic decisions
    MID_LEVEL = "mid_level"   # Tactical decisions
    LOW_LEVEL = "low_level"   # Operational decisions


class ExplorationStrategy(Enum):
    """Exploration strategies for RL agents."""
    EPSILON_GREEDY = "epsilon_greedy"
    CURIOSITY_DRIVEN = "curiosity_driven"
    INTRINSIC_MOTIVATION = "intrinsic_motivation"
    RANDOM_NETWORK_DISTILLATION = "random_network_distillation"
    INFORMATION_GAIN = "information_gain"


@dataclass
class RLAgent:
    """Reinforcement learning agent specification."""
    agent_id: str
    algorithm: RLAlgorithm
    policy_network: Dict[str, Any]
    value_network: Optional[Dict[str, Any]] = None
    experience_buffer: List[Dict[str, Any]] = field(default_factory=list)
    learning_rate: float = 0.001
    exploration_strategy: ExplorationStrategy = ExplorationStrategy.EPSILON_GREEDY
    
    def add_experience(self, state: Any, action: Any, reward: float, next_state: Any, done: bool) -> None:
        """Add experience to the agent's buffer."""
        experience = {
            'state': state,
            'action': action,
            'reward': reward,
            'next_state': next_state,
            'done': done,
            'timestamp': time.time()
        }
        self.experience_buffer.append(experience)
        
        # Limit buffer size
        max_buffer_size = 10000
        if len(self.experience_buffer) > max_buffer_size:
            self.experience_buffer = self.experience_buffer[-max_buffer_size:]


@dataclass
class MultiAgentEnvironment:
    """Multi-agent environment specification."""
    env_id: str
    agents: List[RLAgent]
    state_space: Dict[str, Any]
    action_space: Dict[str, Any]
    reward_structure: Dict[str, Any]
    learning_type: MultiAgentLearningType
    
    def get_agent_count(self) -> int:
        """Get the number of agents in the environment."""
        return len(self.agents)


@dataclass
class HierarchicalTask:
    """Hierarchical reinforcement learning task."""
    task_id: str
    level: HierarchicalLevel
    parent_task: Optional[str] = None
    subtasks: List[str] = field(default_factory=list)
    goal_condition: Dict[str, Any] = field(default_factory=dict)
    time_horizon: int = 100


@dataclass
class CuriosityModule:
    """Curiosity-driven exploration module."""
    module_id: str
    intrinsic_reward_weight: float = 0.1
    prediction_error_threshold: float = 0.5
    novelty_bonus_decay: float = 0.99
    exploration_history: List[Dict[str, Any]] = field(default_factory=list)


class MultiAgentReinforcementLearning:
    """
    Multi-agent reinforcement learning system for component coordination.
    
    Implements various multi-agent RL algorithms for coordinating AI components
    and optimizing system-wide performance through cooperative and competitive learning.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize multi-agent RL system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("multi_agent_reinforcement_learning")
        
        # Multi-agent environments
        self.environments: Dict[str, MultiAgentEnvironment] = {}
        self.training_history: List[Dict[str, Any]] = []
        
        # Algorithm configurations
        self.algorithm_configs = {
            RLAlgorithm.PPO: {
                'learning_rate': 0.0003,
                'clip_ratio': 0.2,
                'value_loss_coef': 0.5,
                'entropy_coef': 0.01,
                'max_grad_norm': 0.5
            },
            RLAlgorithm.SAC: {
                'learning_rate': 0.0003,
                'alpha': 0.2,
                'tau': 0.005,
                'gamma': 0.99,
                'buffer_size': 1000000
            },
            RLAlgorithm.MADDPG: {
                'learning_rate': 0.001,
                'tau': 0.01,
                'gamma': 0.95,
                'batch_size': 1024,
                'update_interval': 100
            }
        }
        
        # Training parameters
        self.max_episodes = 1000
        self.episode_length = 200
        self.update_frequency = 10
    
    async def train_multi_agent_system(self,
                                     environment: MultiAgentEnvironment,
                                     num_episodes: int,
                                     constraints: Dict[SafetyConstraint, float]) -> Optional[Dict[str, Any]]:
        """
        Train a multi-agent reinforcement learning system.
        
        Args:
            environment: Multi-agent environment specification
            num_episodes: Number of training episodes
            constraints: Safety constraints for training
            
        Returns:
            Training results or None if failed
        """
        self.logger.info(f"Starting multi-agent RL training for environment {environment.env_id}")
        
        if environment.get_agent_count() < 2:
            self.logger.warning(f"Multi-agent environment requires at least 2 agents, got {environment.get_agent_count()}")
            return None
        
        # Register environment
        self.environments[environment.env_id] = environment
        
        # Generate multi-agent training code
        training_code = self._generate_multi_agent_training_code(
            environment, num_episodes
        )
        
        # Execute training in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(
            training_code, timeout=800
        )
        
        if not success:
            self.logger.error(f"Multi-agent RL training failed: {output}")
            return None
        
        # Parse training results
        try:
            lines = output.strip().split('\n')
            result_line = [line for line in lines if line.startswith('MARL_TRAINING_RESULT:')]
            if not result_line:
                return None
            
            result_str = result_line[0].replace('MARL_TRAINING_RESULT:', '')
            training_result = json.loads(result_str)
            
            # Store training history
            self.training_history.append({
                'environment_id': environment.env_id,
                'num_agents': environment.get_agent_count(),
                'learning_type': environment.learning_type.value,
                'num_episodes': num_episodes,
                'result': training_result,
                'timestamp': time.time()
            })
            
            self.logger.info(f"Multi-agent RL training completed for environment {environment.env_id}")
            return training_result
            
        except Exception as e:
            self.logger.error(f"Failed to parse multi-agent training results: {e}")
            return None
    
    def _generate_multi_agent_training_code(self,
                                          environment: MultiAgentEnvironment,
                                          num_episodes: int) -> str:
        """Generate code for multi-agent RL training."""
        # Convert environment to serializable format
        env_data = {
            'env_id': environment.env_id,
            'num_agents': environment.get_agent_count(),
            'state_space': environment.state_space,
            'action_space': environment.action_space,
            'reward_structure': environment.reward_structure,
            'learning_type': environment.learning_type.value
        }
        
        agents_data = []
        for agent in environment.agents:
            agents_data.append({
                'agent_id': agent.agent_id,
                'algorithm': agent.algorithm.value,
                'learning_rate': agent.learning_rate,
                'exploration_strategy': agent.exploration_strategy.value
            })
        
        code = f"""
import numpy as np
import json
import time
import random

# Multi-agent RL training simulation
env_data = {env_data}
agents_data = {agents_data}
num_episodes = {num_episodes}
episode_length = {self.episode_length}

# Simulate multi-agent training process
np.random.seed(42)
start_time = time.time()

# Initialize agent policies and values
agent_policies = {{}}
agent_values = {{}}
agent_experiences = {{}}

for agent_data in agents_data:
    agent_id = agent_data['agent_id']
    algorithm = agent_data['algorithm']
    
    # Initialize policy network (simplified)
    agent_policies[agent_id] = {{
        'weights': np.random.normal(0, 0.1, (64, 32)).tolist(),
        'biases': np.random.normal(0, 0.01, 32).tolist(),
        'algorithm': algorithm
    }}
    
    # Initialize value network for actor-critic methods
    if algorithm in ['ppo', 'a3c', 'sac']:
        agent_values[agent_id] = {{
            'weights': np.random.normal(0, 0.1, (32, 1)).tolist(),
            'biases': np.random.normal(0, 0.01, 1).tolist()
        }}
    
    agent_experiences[agent_id] = []

# Training loop
episode_rewards = []
cooperation_scores = []
competition_scores = []

learning_type = env_data['learning_type']
num_agents = env_data['num_agents']

for episode in range(num_episodes):
    # Initialize episode
    episode_agent_rewards = {{agent_data['agent_id']: 0.0 for agent_data in agents_data}}
    episode_cooperation = 0.0
    episode_competition = 0.0
    
    # Simulate episode
    for step in range(episode_length):
        # Agent actions and interactions
        agent_actions = {{}}
        
        for agent_data in agents_data:
            agent_id = agent_data['agent_id']
            algorithm = agent_data['algorithm']
            
            # Simulate action selection
            if algorithm == 'ppo':
                # PPO action selection
                exploration_rate = max(0.01, 0.3 * (1.0 - episode / num_episodes))
                if random.random() < exploration_rate:
                    action = random.uniform(-1, 1)  # Random action
                else:
                    # Policy action (simplified)
                    action = np.tanh(np.random.normal(0, 0.5))
                    
            elif algorithm == 'sac':
                # SAC action selection (stochastic policy)
                action = np.tanh(np.random.normal(0, 0.3))
                
            elif algorithm == 'maddpg':
                # MADDPG action selection
                action = np.tanh(np.random.normal(0, 0.4))
                
            else:  # Default
                action = np.tanh(np.random.normal(0, 0.5))
            
            agent_actions[agent_id] = action
        
        # Calculate rewards based on learning type
        step_rewards = {{}}
        
        if learning_type == 'cooperative':
            # Cooperative rewards - agents benefit from coordination
            coordination_bonus = 0.0
            action_values = list(agent_actions.values())
            
            # Reward for similar actions (cooperation)
            if len(action_values) > 1:
                action_variance = np.var(action_values)
                coordination_bonus = max(0, 0.5 - action_variance)
            
            base_reward = 0.1 + coordination_bonus
            for agent_id in agent_actions:
                step_rewards[agent_id] = base_reward + np.random.normal(0, 0.05)
            
            episode_cooperation += coordination_bonus
            
        elif learning_type == 'competitive':
            # Competitive rewards - zero-sum game
            action_values = list(agent_actions.values())
            
            # Rank agents by action values
            agent_rankings = sorted(agent_actions.items(), key=lambda x: x[1], reverse=True)
            
            for i, (agent_id, action) in enumerate(agent_rankings):
                # Higher ranking = higher reward
                rank_reward = (len(agent_rankings) - i) / len(agent_rankings)
                step_rewards[agent_id] = rank_reward + np.random.normal(0, 0.02)
            
            episode_competition += np.var(action_values)
            
        elif learning_type == 'mixed_motive':
            # Mixed cooperative and competitive elements
            action_values = list(agent_actions.values())
            
            # Cooperative component
            if len(action_values) > 1:
                cooperation_reward = max(0, 0.3 - np.var(action_values))
            else:
                cooperation_reward = 0.0
            
            # Competitive component
            for agent_id, action in agent_actions.items():
                competitive_reward = action * 0.2  # Reward for higher actions
                total_reward = cooperation_reward + competitive_reward
                step_rewards[agent_id] = total_reward + np.random.normal(0, 0.03)
            
            episode_cooperation += cooperation_reward
            episode_competition += np.std(action_values) if len(action_values) > 1 else 0
            
        else:  # self_play or population_based
            # Self-play rewards
            for agent_id, action in agent_actions.items():
                # Reward based on action quality and exploration
                base_reward = 0.2 + abs(action) * 0.1
                step_rewards[agent_id] = base_reward + np.random.normal(0, 0.04)
        
        # Update episode rewards
        for agent_id, reward in step_rewards.items():
            episode_agent_rewards[agent_id] += reward
        
        # Store experiences (simplified)
        for agent_data in agents_data:
            agent_id = agent_data['agent_id']
            experience = {{
                'step': step,
                'action': agent_actions[agent_id],
                'reward': step_rewards[agent_id],
                'episode': episode
            }}
            agent_experiences[agent_id].append(experience)
    
    # Episode statistics
    total_episode_reward = sum(episode_agent_rewards.values())
    episode_rewards.append(total_episode_reward)
    cooperation_scores.append(episode_cooperation / episode_length)
    competition_scores.append(episode_competition / episode_length)
    
    # Policy updates (simplified)
    if episode % {self.update_frequency} == 0:
        for agent_data in agents_data:
            agent_id = agent_data['agent_id']
            algorithm = agent_data['algorithm']
            learning_rate = agent_data['learning_rate']
            
            # Simulate policy update
            recent_rewards = [exp['reward'] for exp in agent_experiences[agent_id][-episode_length:]]
            avg_reward = np.mean(recent_rewards) if recent_rewards else 0.0
            
            # Update policy weights (simplified gradient update)
            policy = agent_policies[agent_id]
            update_magnitude = learning_rate * avg_reward * 0.1
            
            for i in range(len(policy['weights'])):
                for j in range(len(policy['weights'][i])):
                    policy['weights'][i][j] += np.random.normal(0, update_magnitude)
            
            for i in range(len(policy['biases'])):
                policy['biases'][i] += np.random.normal(0, update_magnitude)

# Calculate final metrics
final_performance = np.mean(episode_rewards[-100:]) if len(episode_rewards) >= 100 else np.mean(episode_rewards)
learning_stability = 1.0 / (1.0 + np.std(episode_rewards[-50:]) if len(episode_rewards) >= 50 else 1.0)
convergence_rate = max(0, (episode_rewards[-1] - episode_rewards[0]) / num_episodes) if len(episode_rewards) > 1 else 0

# Multi-agent specific metrics
avg_cooperation = np.mean(cooperation_scores) if cooperation_scores else 0.0
avg_competition = np.mean(competition_scores) if competition_scores else 0.0
coordination_efficiency = avg_cooperation / (avg_cooperation + avg_competition + 1e-6)

# Individual agent performance
agent_performances = {{}}
for agent_data in agents_data:
    agent_id = agent_data['agent_id']
    agent_rewards = [exp['reward'] for exp in agent_experiences[agent_id]]
    agent_performances[agent_id] = {{
        'avg_reward': float(np.mean(agent_rewards)) if agent_rewards else 0.0,
        'total_experiences': len(agent_experiences[agent_id]),
        'final_policy': agent_policies[agent_id]
    }}

training_time = time.time() - start_time

result = {{
    'final_performance': float(final_performance),
    'learning_stability': float(learning_stability),
    'convergence_rate': float(convergence_rate),
    'avg_cooperation_score': float(avg_cooperation),
    'avg_competition_score': float(avg_competition),
    'coordination_efficiency': float(coordination_efficiency),
    'agent_performances': agent_performances,
    'episode_rewards': episode_rewards[-20:],  # Last 20 episodes
    'num_episodes': num_episodes,
    'learning_type': learning_type,
    'training_time': float(training_time)
}}

print(f"MARL_TRAINING_RESULT:{{json.dumps(result)}}")
"""
        return code
    
    def create_multi_agent_environment(self,
                                     env_id: str,
                                     agents: List[RLAgent],
                                     state_space: Dict[str, Any],
                                     action_space: Dict[str, Any],
                                     reward_structure: Dict[str, Any],
                                     learning_type: MultiAgentLearningType) -> MultiAgentEnvironment:
        """Create a multi-agent environment."""
        return MultiAgentEnvironment(
            env_id=env_id,
            agents=agents,
            state_space=state_space,
            action_space=action_space,
            reward_structure=reward_structure,
            learning_type=learning_type
        )
    
    def create_rl_agent(self,
                       agent_id: str,
                       algorithm: RLAlgorithm,
                       learning_rate: float = 0.001,
                       exploration_strategy: ExplorationStrategy = ExplorationStrategy.EPSILON_GREEDY) -> RLAgent:
        """Create a reinforcement learning agent."""
        return RLAgent(
            agent_id=agent_id,
            algorithm=algorithm,
            policy_network={'initialized': True},
            learning_rate=learning_rate,
            exploration_strategy=exploration_strategy
        )


class HierarchicalReinforcementLearning:
    """
    Hierarchical reinforcement learning for complex task decomposition.
    
    Implements hierarchical RL algorithms for breaking down complex tasks
    into manageable subtasks with different temporal abstractions.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize hierarchical RL system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("hierarchical_reinforcement_learning")
        
        # Hierarchical task structure
        self.task_hierarchy: Dict[str, HierarchicalTask] = {}
        self.level_policies: Dict[HierarchicalLevel, Dict[str, Any]] = {}
        
        # HRL parameters
        self.temporal_abstractions = {
            HierarchicalLevel.HIGH_LEVEL: 1000,   # 1000 steps
            HierarchicalLevel.MID_LEVEL: 100,    # 100 steps
            HierarchicalLevel.LOW_LEVEL: 10      # 10 steps
        }
        
        # Training history
        self.hrl_training_history: List[Dict[str, Any]] = []
    
    async def train_hierarchical_policy(self,
                                      root_task: HierarchicalTask,
                                      num_episodes: int,
                                      constraints: Dict[SafetyConstraint, float]) -> Optional[Dict[str, Any]]:
        """
        Train hierarchical reinforcement learning policies.
        
        Args:
            root_task: Root task in the hierarchy
            num_episodes: Number of training episodes
            constraints: Safety constraints
            
        Returns:
            Training results or None if failed
        """
        self.logger.info(f"Starting hierarchical RL training for task {root_task.task_id}")
        
        # Build task hierarchy
        self._build_task_hierarchy(root_task)
        
        # Generate hierarchical training code
        training_code = self._generate_hierarchical_training_code(
            root_task, num_episodes
        )
        
        # Execute training in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(
            training_code, timeout=600
        )
        
        if not success:
            self.logger.error(f"Hierarchical RL training failed: {output}")
            return None
        
        # Parse training results
        try:
            lines = output.strip().split('\n')
            result_line = [line for line in lines if line.startswith('HRL_TRAINING_RESULT:')]
            if not result_line:
                return None
            
            result_str = result_line[0].replace('HRL_TRAINING_RESULT:', '')
            training_result = json.loads(result_str)
            
            # Store training history
            self.hrl_training_history.append({
                'root_task_id': root_task.task_id,
                'task_level': root_task.level.value,
                'num_episodes': num_episodes,
                'result': training_result,
                'timestamp': time.time()
            })
            
            self.logger.info(f"Hierarchical RL training completed for task {root_task.task_id}")
            return training_result
            
        except Exception as e:
            self.logger.error(f"Failed to parse hierarchical training results: {e}")
            return None
    
    def _build_task_hierarchy(self, root_task: HierarchicalTask) -> None:
        """Build the task hierarchy structure."""
        self.task_hierarchy[root_task.task_id] = root_task
        
        # Initialize policies for each level if not exists
        for level in HierarchicalLevel:
            if level not in self.level_policies:
                self.level_policies[level] = {
                    'policy_network': {'initialized': True},
                    'value_network': {'initialized': True},
                    'temporal_abstraction': self.temporal_abstractions[level]
                }
    
    def _generate_hierarchical_training_code(self,
                                           root_task: HierarchicalTask,
                                           num_episodes: int) -> str:
        """Generate code for hierarchical RL training."""
        task_data = {
            'task_id': root_task.task_id,
            'level': root_task.level.value,
            'subtasks': root_task.subtasks,
            'goal_condition': root_task.goal_condition,
            'time_horizon': root_task.time_horizon
        }
        
        code = f"""
import numpy as np
import json
import time

# Hierarchical RL training simulation
task_data = {task_data}
num_episodes = {num_episodes}
temporal_abstractions = {dict((level.value, abstraction) for level, abstraction in self.temporal_abstractions.items())}

# Simulate hierarchical training process
np.random.seed(42)
start_time = time.time()

# Initialize hierarchical policies
high_level_policy = {{
    'weights': np.random.normal(0, 0.1, (32, 16)).tolist(),
    'biases': np.random.normal(0, 0.01, 16).tolist()
}}

mid_level_policy = {{
    'weights': np.random.normal(0, 0.1, (16, 8)).tolist(),
    'biases': np.random.normal(0, 0.01, 8).tolist()
}}

low_level_policy = {{
    'weights': np.random.normal(0, 0.1, (8, 4)).tolist(),
    'biases': np.random.normal(0, 0.01, 4).tolist()
}}

# Training metrics
episode_rewards = []
task_completion_rates = []
hierarchy_efficiency_scores = []

task_level = task_data['level']
time_horizon = task_data['time_horizon']

for episode in range(num_episodes):
    episode_reward = 0.0
    tasks_completed = 0
    total_tasks = len(task_data['subtasks']) + 1  # Include root task
    
    # High-level decision making
    high_level_steps = time_horizon // temporal_abstractions['high_level']
    
    for high_step in range(max(1, high_level_steps)):
        # High-level policy selects subgoals
        high_level_action = np.tanh(np.random.normal(0, 0.3))
        
        # Mid-level policy execution
        mid_level_steps = temporal_abstractions['high_level'] // temporal_abstractions['mid_level']
        
        for mid_step in range(max(1, mid_level_steps)):
            # Mid-level policy selects sub-subgoals
            mid_level_action = np.tanh(np.random.normal(0, 0.4))
            
            # Low-level policy execution
            low_level_steps = temporal_abstractions['mid_level'] // temporal_abstractions['low_level']
            
            for low_step in range(max(1, low_level_steps)):
                # Low-level policy selects primitive actions
                low_level_action = np.tanh(np.random.normal(0, 0.5))
                
                # Calculate reward based on action and hierarchy level
                base_reward = 0.1
                
                # Hierarchy bonus - higher levels get bonus for coordination
                if task_level == 'high_level':
                    hierarchy_bonus = 0.05 * abs(high_level_action)
                elif task_level == 'mid_level':
                    hierarchy_bonus = 0.03 * abs(mid_level_action)
                else:
                    hierarchy_bonus = 0.01 * abs(low_level_action)
                
                # Temporal consistency bonus
                temporal_bonus = 0.02 * (1.0 - abs(high_level_action - mid_level_action))
                
                step_reward = base_reward + hierarchy_bonus + temporal_bonus
                step_reward += np.random.normal(0, 0.02)
                
                episode_reward += step_reward
                
                # Task completion check (simplified)
                completion_probability = min(0.1, abs(low_level_action) * 0.05)
                if np.random.random() < completion_probability:
                    tasks_completed += 1
                    episode_reward += 1.0  # Completion bonus
    
    # Episode statistics
    episode_rewards.append(episode_reward)
    completion_rate = tasks_completed / total_tasks
    task_completion_rates.append(completion_rate)
    
    # Hierarchy efficiency (how well levels coordinate)
    efficiency_score = min(1.0, episode_reward / (time_horizon * 0.15))
    hierarchy_efficiency_scores.append(efficiency_score)
    
    # Policy updates (simplified)
    if episode % 10 == 0:
        # Update policies based on recent performance
        recent_rewards = episode_rewards[-10:]
        avg_recent_reward = np.mean(recent_rewards)
        
        # High-level policy update
        high_update_magnitude = 0.001 * avg_recent_reward
        for i in range(len(high_level_policy['weights'])):
            for j in range(len(high_level_policy['weights'][i])):
                high_level_policy['weights'][i][j] += np.random.normal(0, high_update_magnitude)
        
        # Mid-level policy update
        mid_update_magnitude = 0.002 * avg_recent_reward
        for i in range(len(mid_level_policy['weights'])):
            for j in range(len(mid_level_policy['weights'][i])):
                mid_level_policy['weights'][i][j] += np.random.normal(0, mid_update_magnitude)
        
        # Low-level policy update
        low_update_magnitude = 0.003 * avg_recent_reward
        for i in range(len(low_level_policy['weights'])):
            for j in range(len(low_level_policy['weights'][i])):
                low_level_policy['weights'][i][j] += np.random.normal(0, low_update_magnitude)

# Calculate final metrics
final_performance = np.mean(episode_rewards[-50:]) if len(episode_rewards) >= 50 else np.mean(episode_rewards)
avg_completion_rate = np.mean(task_completion_rates)
avg_hierarchy_efficiency = np.mean(hierarchy_efficiency_scores)

# Learning progress
learning_progress = (episode_rewards[-1] - episode_rewards[0]) / num_episodes if len(episode_rewards) > 1 else 0
convergence_stability = 1.0 / (1.0 + np.std(episode_rewards[-20:]) if len(episode_rewards) >= 20 else 1.0)

# Temporal abstraction effectiveness
temporal_effectiveness = avg_hierarchy_efficiency * avg_completion_rate

training_time = time.time() - start_time

result = {{
    'final_performance': float(final_performance),
    'avg_task_completion_rate': float(avg_completion_rate),
    'hierarchy_efficiency': float(avg_hierarchy_efficiency),
    'learning_progress': float(learning_progress),
    'convergence_stability': float(convergence_stability),
    'temporal_effectiveness': float(temporal_effectiveness),
    'episode_rewards': episode_rewards[-20:],  # Last 20 episodes
    'policies': {{
        'high_level': high_level_policy,
        'mid_level': mid_level_policy,
        'low_level': low_level_policy
    }},
    'num_episodes': num_episodes,
    'task_level': task_level,
    'training_time': float(training_time)
}}

print(f"HRL_TRAINING_RESULT:{{json.dumps(result)}}")
"""
        return code
    
    def create_hierarchical_task(self,
                               task_id: str,
                               level: HierarchicalLevel,
                               goal_condition: Dict[str, Any],
                               time_horizon: int = 100,
                               parent_task: Optional[str] = None,
                               subtasks: Optional[List[str]] = None) -> HierarchicalTask:
        """Create a hierarchical task."""
        return HierarchicalTask(
            task_id=task_id,
            level=level,
            parent_task=parent_task,
            subtasks=subtasks or [],
            goal_condition=goal_condition,
            time_horizon=time_horizon
        )


class CuriosityDrivenExploration:
    """
    Curiosity-driven exploration system for autonomous system improvement.
    
    Implements intrinsic motivation and curiosity mechanisms to drive
    exploration and learning in novel or uncertain environments.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize curiosity-driven exploration system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("curiosity_driven_exploration")
        
        # Curiosity modules
        self.curiosity_modules: Dict[str, CuriosityModule] = {}
        self.exploration_history: List[Dict[str, Any]] = []
        
        # Intrinsic motivation parameters
        self.intrinsic_reward_weight = 0.1
        self.novelty_threshold = 0.5
        self.prediction_error_weight = 0.3
    
    async def generate_intrinsic_rewards(self,
                                       module_id: str,
                                       observations: List[Dict[str, Any]],
                                       actions: List[Dict[str, Any]]) -> Optional[List[float]]:
        """
        Generate intrinsic rewards based on curiosity and novelty.
        
        Args:
            module_id: Curiosity module identifier
            observations: Sequence of observations
            actions: Sequence of actions taken
            
        Returns:
            List of intrinsic rewards or None if failed
        """
        self.logger.info(f"Generating intrinsic rewards for module {module_id}")
        
        if module_id not in self.curiosity_modules:
            # Create new curiosity module
            self.curiosity_modules[module_id] = CuriosityModule(
                module_id=module_id,
                intrinsic_reward_weight=self.intrinsic_reward_weight
            )
        
        curiosity_module = self.curiosity_modules[module_id]
        
        # Generate curiosity computation code
        curiosity_code = self._generate_curiosity_computation_code(
            curiosity_module, observations, actions
        )
        
        # Execute curiosity computation in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(
            curiosity_code, timeout=180
        )
        
        if not success:
            self.logger.error(f"Curiosity computation failed: {output}")
            return None
        
        # Parse curiosity results
        try:
            lines = output.strip().split('\n')
            result_line = [line for line in lines if line.startswith('CURIOSITY_REWARDS:')]
            if not result_line:
                return None
            
            result_str = result_line[0].replace('CURIOSITY_REWARDS:', '')
            curiosity_data = json.loads(result_str)
            
            intrinsic_rewards = curiosity_data.get('intrinsic_rewards', [])
            
            # Update curiosity module history
            curiosity_module.exploration_history.append({
                'observations': observations,
                'actions': actions,
                'intrinsic_rewards': intrinsic_rewards,
                'timestamp': time.time()
            })
            
            # Store exploration history
            self.exploration_history.append({
                'module_id': module_id,
                'num_observations': len(observations),
                'avg_intrinsic_reward': statistics.mean(intrinsic_rewards) if intrinsic_rewards else 0.0,
                'timestamp': time.time()
            })
            
            self.logger.info(f"Generated {len(intrinsic_rewards)} intrinsic rewards for module {module_id}")
            return intrinsic_rewards
            
        except Exception as e:
            self.logger.error(f"Failed to parse curiosity results: {e}")
            return None
    
    def _generate_curiosity_computation_code(self,
                                           curiosity_module: CuriosityModule,
                                           observations: List[Dict[str, Any]],
                                           actions: List[Dict[str, Any]]) -> str:
        """Generate code for curiosity-driven reward computation."""
        module_data = {
            'module_id': curiosity_module.module_id,
            'intrinsic_reward_weight': curiosity_module.intrinsic_reward_weight,
            'prediction_error_threshold': curiosity_module.prediction_error_threshold,
            'novelty_bonus_decay': curiosity_module.novelty_bonus_decay
        }
        
        code = f"""
import numpy as np
import json
import time

# Curiosity-driven exploration simulation
module_data = {module_data}
observations = {observations}
actions = {actions}

# Simulate curiosity computation process
np.random.seed(42)
start_time = time.time()

# Extract features from observations and actions
observation_features = []
action_features = []

for obs in observations:
    # Convert observation to feature vector (simplified)
    feature_vector = []
    for key, value in obs.items():
        if isinstance(value, (int, float)):
            feature_vector.append(float(value))
        elif isinstance(value, str):
            # Simple string hash to number
            feature_vector.append(float(hash(value) % 1000) / 1000.0)
        elif isinstance(value, list):
            feature_vector.extend([float(v) if isinstance(v, (int, float)) else 0.0 for v in value[:5]])
    
    # Pad or truncate to fixed size
    while len(feature_vector) < 10:
        feature_vector.append(0.0)
    observation_features.append(feature_vector[:10])

for action in actions:
    # Convert action to feature vector
    feature_vector = []
    for key, value in action.items():
        if isinstance(value, (int, float)):
            feature_vector.append(float(value))
        elif isinstance(value, str):
            feature_vector.append(float(hash(value) % 1000) / 1000.0)
        elif isinstance(value, list):
            feature_vector.extend([float(v) if isinstance(v, (int, float)) else 0.0 for v in value[:3]])
    
    # Pad or truncate to fixed size
    while len(feature_vector) < 5:
        feature_vector.append(0.0)
    action_features.append(feature_vector[:5])

# Calculate intrinsic rewards
intrinsic_rewards = []
intrinsic_reward_weight = module_data['intrinsic_reward_weight']
prediction_error_threshold = module_data['prediction_error_threshold']
novelty_bonus_decay = module_data['novelty_bonus_decay']

for i in range(len(observation_features)):
    obs_features = np.array(observation_features[i])
    
    if i < len(action_features):
        action_features_i = np.array(action_features[i])
    else:
        action_features_i = np.zeros(5)
    
    # Novelty detection based on feature uniqueness
    novelty_score = 0.0
    
    # Compare with previous observations
    for j in range(max(0, i - 10), i):  # Look at last 10 observations
        prev_obs = np.array(observation_features[j])
        similarity = 1.0 / (1.0 + np.linalg.norm(obs_features - prev_obs))
        novelty_score += (1.0 - similarity)
    
    if i > 0:
        novelty_score = novelty_score / min(i, 10)
    else:
        novelty_score = 1.0  # First observation is novel
    
    # Prediction error (simplified)
    if i > 0:
        # Predict current observation from previous observation and action
        prev_obs = np.array(observation_features[i-1])
        prev_action = np.array(action_features[i-1]) if i-1 < len(action_features) else np.zeros(5)
        
        # Simple linear prediction
        predicted_obs = prev_obs + prev_action[:len(prev_obs)] * 0.1
        prediction_error = np.linalg.norm(obs_features - predicted_obs)
        
        # Normalize prediction error
        prediction_error = min(1.0, prediction_error / 2.0)
    else:
        prediction_error = 0.5  # Default for first observation
    
    # Information gain (based on action diversity)
    information_gain = 0.0
    if i < len(action_features):
        # Compare action with recent actions
        for j in range(max(0, i - 5), i):
            if j < len(action_features):
                prev_action = np.array(action_features[j])
                action_diversity = np.linalg.norm(action_features_i - prev_action)
                information_gain += action_diversity
        
        if i > 0:
            information_gain = information_gain / min(i, 5)
    
    # Combine curiosity components
    curiosity_reward = (0.4 * novelty_score + 
                       0.4 * prediction_error + 
                       0.2 * information_gain)
    
    # Apply intrinsic reward weight
    intrinsic_reward = intrinsic_reward_weight * curiosity_reward
    
    # Apply novelty decay
    decay_factor = novelty_bonus_decay ** i
    intrinsic_reward *= decay_factor
    
    intrinsic_rewards.append(float(intrinsic_reward))

# Calculate curiosity statistics
avg_novelty = np.mean([r / intrinsic_reward_weight for r in intrinsic_rewards]) if intrinsic_rewards else 0.0
exploration_diversity = np.std(intrinsic_rewards) if len(intrinsic_rewards) > 1 else 0.0
total_curiosity = sum(intrinsic_rewards)

computation_time = time.time() - start_time

result = {{
    'intrinsic_rewards': intrinsic_rewards,
    'avg_novelty_score': float(avg_novelty),
    'exploration_diversity': float(exploration_diversity),
    'total_curiosity_reward': float(total_curiosity),
    'num_observations': len(observations),
    'num_actions': len(actions),
    'computation_time': float(computation_time)
}}

print(f"CURIOSITY_REWARDS:{{json.dumps(result)}}")
"""
        return code
    
    def get_exploration_statistics(self) -> Dict[str, Any]:
        """Get curiosity-driven exploration statistics."""
        if not self.exploration_history:
            return {
                'total_explorations': 0,
                'active_modules': 0,
                'avg_intrinsic_reward': 0.0
            }
        
        total_explorations = len(self.exploration_history)
        active_modules = len(self.curiosity_modules)
        
        avg_intrinsic_reward = statistics.mean([
            h['avg_intrinsic_reward'] for h in self.exploration_history
        ])
        
        # Recent exploration activity (last 24 hours)
        recent_cutoff = time.time() - 24 * 3600
        recent_explorations = sum(1 for h in self.exploration_history if h['timestamp'] > recent_cutoff)
        
        return {
            'total_explorations': total_explorations,
            'recent_explorations': recent_explorations,
            'active_modules': active_modules,
            'avg_intrinsic_reward': avg_intrinsic_reward,
            'exploration_diversity': statistics.stdev([h['avg_intrinsic_reward'] for h in self.exploration_history]) if len(self.exploration_history) > 1 else 0.0
        }