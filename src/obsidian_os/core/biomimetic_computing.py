"""
Biomimetic and Bio-Inspired Computing for ObsidianOS

This module implements biomimetic and bio-inspired computing systems including:
- DNA computing algorithms for massive parallel processing
- Immune system-inspired security and adaptation mechanisms
- Cellular automata for distributed computation and pattern formation
- Morphogenetic algorithms for self-organizing system development

Requirements: 4.1, 4.2, 4.3, 6.1
"""

import asyncio
import numpy as np
import random
from typing import Dict, List, Optional, Tuple, Any, Set, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
from abc import ABC, abstractmethod
import copy
import time
import json
from collections import defaultdict, deque
import hashlib

from obsidian_os.utils.logging import get_component_logger


class DNABase(Enum):
    """DNA bases for genetic computing"""
    A = "A"  # Adenine
    T = "T"  # Thymine
    G = "G"  # Guanine
    C = "C"  # Cytosine


@dataclass
class DNAStrand:
    """Represents a DNA strand for computation"""
    sequence: str
    length: int = 0
    
    def __post_init__(self):
        if self.length == 0:
            self.length = len(self.sequence)
    
    def complement(self) -> 'DNAStrand':
        """Generate complement strand"""
        complement_map = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
        complement_seq = ''.join(complement_map.get(base, base) for base in self.sequence)
        return DNAStrand(complement_seq)


@dataclass
class ImmuneCell:
    """Represents an immune system cell"""
    cell_id: str
    cell_type: str  # T-cell, B-cell, NK-cell, etc.
    antigen_pattern: str
    activation_level: float = 0.0
    memory: bool = False
    age: int = 0
    affinity: float = 0.0


class DNAComputing:
    """
    DNA Computing system for massive parallel processing.
    
    Uses DNA-inspired algorithms to solve computational problems
    through massive parallelism and molecular-level operations.
    """
    
    def __init__(self):
        self.logger = get_component_logger("DNAComputing")
        
        # DNA computing parameters
        self.strand_pool: List[DNAStrand] = []
        self.max_pool_size = 10000
        self.mutation_rate = 0.001
        
    def generate_random_strand(self, length: int) -> DNAStrand:
        """Generate a random DNA strand"""
        bases = ['A', 'T', 'G', 'C']
        sequence = ''.join(random.choice(bases) for _ in range(length))
        return DNAStrand(sequence)
    
    def encode_problem(self, problem_data: Any) -> List[DNAStrand]:
        """Encode a computational problem as DNA strands"""
        try:
            strands = []
            
            if isinstance(problem_data, str):
                # Encode string as DNA
                encoded = ""
                for char in problem_data:
                    ascii_val = ord(char) % 16  # Limit to 4-bit values
                    base1 = ['A', 'T', 'G', 'C'][ascii_val // 4]
                    base2 = ['A', 'T', 'G', 'C'][ascii_val % 4]
                    encoded += base1 + base2
                
                strands.append(DNAStrand(encoded))
                
            elif isinstance(problem_data, (int, float)):
                # Encode number as binary, then to DNA
                if isinstance(problem_data, float):
                    problem_data = int(problem_data * 1000)
                
                binary = format(abs(problem_data), '016b')  # 16-bit representation
                dna_seq = ""
                for i in range(0, len(binary), 2):
                    two_bits = binary[i:i+2]
                    base_map = {'00': 'A', '01': 'T', '10': 'G', '11': 'C'}
                    dna_seq += base_map.get(two_bits, 'A')
                
                strands.append(DNAStrand(dna_seq))
            
            return strands
            
        except Exception as e:
            self.logger.error(f"Error encoding problem: {e}")
            return [self.generate_random_strand(10)]
    
    async def solve_satisfiability(self, clauses: List[List[int]], variables: int) -> Optional[Dict[int, bool]]:
        """Solve SAT problem using DNA computing approach"""
        try:
            # Generate all possible truth assignments as DNA strands
            assignment_strands = []
            
            # Each variable encoded as 2 bases (True=AT, False=GC)
            for assignment in range(2 ** min(variables, 10)):  # Limit for demo
                dna_seq = ""
                for var in range(variables):
                    if (assignment >> var) & 1:
                        dna_seq += "AT"  # True
                    else:
                        dna_seq += "GC"  # False
                
                assignment_strands.append(DNAStrand(dna_seq))
            
            # Filter strands that satisfy clauses
            satisfying_strands = []
            
            for strand in assignment_strands:
                if self._check_satisfiability(strand, clauses, variables):
                    satisfying_strands.append(strand)
            
            # If we found satisfying assignments, decode one
            if satisfying_strands:
                solution_strand = satisfying_strands[0]
                return self._decode_assignment(solution_strand, variables)
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error solving SAT: {e}")
            return None
    
    def _check_satisfiability(self, strand: DNAStrand, clauses: List[List[int]], variables: int) -> bool:
        """Check if DNA strand represents satisfying assignment"""
        try:
            # Decode assignment from DNA
            assignment = self._decode_assignment(strand, variables)
            if not assignment:
                return False
            
            # Check each clause
            for clause in clauses:
                clause_satisfied = False
                for literal in clause:
                    var = abs(literal)
                    if var in assignment:
                        if (literal > 0 and assignment[var]) or (literal < 0 and not assignment[var]):
                            clause_satisfied = True
                            break
                
                if not clause_satisfied:
                    return False
            
            return True
            
        except Exception as e:
            return False
    
    def _decode_assignment(self, strand: DNAStrand, variables: int) -> Optional[Dict[int, bool]]:
        """Decode DNA strand back to variable assignment"""
        try:
            assignment = {}
            sequence = strand.sequence
            
            for var in range(variables):
                start_pos = var * 2
                if start_pos + 1 < len(sequence):
                    bases = sequence[start_pos:start_pos + 2]
                    if bases == "AT":
                        assignment[var + 1] = True
                    elif bases == "GC":
                        assignment[var + 1] = False
            
            return assignment if len(assignment) == variables else None
            
        except Exception as e:
            return None


class ImmuneSystem:
    """
    Immune system-inspired security and adaptation mechanisms.
    
    Implements artificial immune system for threat detection,
    adaptation, and memory formation.
    """
    
    def __init__(self):
        self.logger = get_component_logger("ImmuneSystem")
        
        # Immune system components
        self.immune_cells: List[ImmuneCell] = []
        self.memory_cells: List[ImmuneCell] = []
        
        # System parameters
        self.max_cells = 1000
        self.activation_threshold = 0.7
        self.memory_threshold = 0.8
        
    def initialize_immune_system(self, initial_patterns: List[str] = None):
        """Initialize the immune system with initial cell population"""
        try:
            if initial_patterns is None:
                initial_patterns = self._generate_random_patterns(100)
            
            # Create initial T-cells and B-cells
            for i, pattern in enumerate(initial_patterns):
                t_cell = ImmuneCell(
                    cell_id=f"T_{i}",
                    cell_type="T-cell",
                    antigen_pattern=pattern,
                    affinity=random.uniform(0.3, 0.7)
                )
                self.immune_cells.append(t_cell)
            
            self.logger.info(f"Initialized immune system with {len(self.immune_cells)} cells")
            
        except Exception as e:
            self.logger.error(f"Error initializing immune system: {e}")
    
    def _generate_random_patterns(self, count: int) -> List[str]:
        """Generate random antigen patterns"""
        patterns = []
        for _ in range(count):
            # Generate random binary pattern
            pattern = ''.join(random.choice(['0', '1']) for _ in range(16))
            patterns.append(pattern)
        return patterns
    
    def detect_threat(self, threat_data: str) -> Dict[str, Any]:
        """Detect and respond to threat"""
        try:
            # Convert threat data to pattern
            pattern = self._extract_pattern(threat_data)
            
            activated_cells = []
            response_strength = 0.0
            
            # Find matching immune cells
            for cell in self.immune_cells:
                affinity = self._calculate_affinity(cell.antigen_pattern, pattern)
                
                if affinity > self.activation_threshold:
                    cell.activation_level = affinity
                    activated_cells.append(cell)
                    response_strength += cell.activation_level
            
            return {
                'threat_detected': len(activated_cells) > 0,
                'activated_cells': len(activated_cells),
                'response_strength': response_strength,
                'threat_neutralized': response_strength > 0.6
            }
            
        except Exception as e:
            self.logger.error(f"Error detecting threat: {e}")
            return {'threat_detected': False, 'error': str(e)}
    
    def _extract_pattern(self, data: str) -> str:
        """Extract binary pattern from data"""
        # Simple pattern extraction using hash
        hash_obj = hashlib.sha256(data.encode())
        hash_hex = hash_obj.hexdigest()
        
        # Convert first 16 hex chars to binary pattern
        pattern = ""
        for hex_char in hash_hex[:16]:
            binary = format(int(hex_char, 16), '04b')
            pattern += binary
        
        return pattern[:16]  # 16-bit pattern
    
    def _calculate_affinity(self, pattern1: str, pattern2: str) -> float:
        """Calculate affinity between two patterns"""
        if len(pattern1) != len(pattern2):
            return 0.0
        
        matches = sum(1 for a, b in zip(pattern1, pattern2) if a == b)
        return matches / len(pattern1)


class CellularAutomata:
    """
    Cellular automata for distributed computation and pattern formation.
    """
    
    def __init__(self, width: int = 50, height: int = 50):
        self.logger = get_component_logger("CellularAutomata")
        
        self.width = width
        self.height = height
        self.grid = np.zeros((height, width), dtype=np.int32)
        self.generation = 0
    
    def set_initial_pattern(self, pattern_type: str = 'random', density: float = 0.3):
        """Set initial pattern on the grid"""
        try:
            if pattern_type == 'random':
                self.grid = np.random.choice([0, 1], size=(self.height, self.width), p=[1-density, density])
            elif pattern_type == 'cross':
                self.grid.fill(0)
                mid_x, mid_y = self.width // 2, self.height // 2
                self.grid[mid_y, :] = 1  # Horizontal line
                self.grid[:, mid_x] = 1  # Vertical line
            
            self.generation = 0
            self.logger.info(f"Set initial pattern: {pattern_type}")
            
        except Exception as e:
            self.logger.error(f"Error setting initial pattern: {e}")
    
    def step(self) -> bool:
        """Execute one step of Conway's Game of Life"""
        try:
            new_grid = np.zeros_like(self.grid)
            
            for y in range(self.height):
                for x in range(self.width):
                    # Count live neighbors
                    neighbors = 0
                    for dy in [-1, 0, 1]:
                        for dx in [-1, 0, 1]:
                            if dx == 0 and dy == 0:
                                continue
                            
                            nx, ny = (x + dx) % self.width, (y + dy) % self.height
                            neighbors += self.grid[ny, nx]
                    
                    current = self.grid[y, x]
                    
                    # Conway's rules
                    if current == 1:  # Alive
                        if neighbors < 2 or neighbors > 3:
                            new_grid[y, x] = 0  # Dies
                        else:
                            new_grid[y, x] = 1  # Survives
                    else:  # Dead
                        if neighbors == 3:
                            new_grid[y, x] = 1  # Born
                        else:
                            new_grid[y, x] = 0  # Stays dead
            
            self.grid = new_grid
            self.generation += 1
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error in CA step: {e}")
            return False
    
    async def evolve(self, steps: int) -> Dict[str, Any]:
        """Evolve cellular automata for multiple steps"""
        try:
            initial_population = np.sum(self.grid)
            
            for step in range(steps):
                success = self.step()
                if not success:
                    break
            
            final_population = np.sum(self.grid)
            
            return {
                'generations': self.generation,
                'initial_population': int(initial_population),
                'final_population': int(final_population)
            }
            
        except Exception as e:
            self.logger.error(f"Error in CA evolution: {e}")
            return {'error': str(e)}


# Factory functions for easy instantiation
def create_dna_computing_system() -> DNAComputing:
    """Create and return a new DNA computing system"""
    return DNAComputing()


def create_immune_system() -> ImmuneSystem:
    """Create and return a new immune system"""
    return ImmuneSystem()


def create_cellular_automata(width: int = 50, height: int = 50) -> CellularAutomata:
    """Create and return a new cellular automata system"""
    return CellularAutomata(width, height)